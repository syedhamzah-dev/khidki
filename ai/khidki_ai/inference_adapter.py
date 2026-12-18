# -*- coding: utf-8 -*-
"""Phase 8 Dedicated AI Inference Adapter & Dashboard Contract Envelope.

Architectural Boundary:
- Owns ONLY structured NLP extraction, evidence spans, confidence/uncertainty,
  latency telemetry, optional Nami conversation response, and dashboard module hints.
- Does NOT render UI, modify backend databases, bypass auth, place calls, invent
  sensor readings, or override backend deterministic triage persistence.
"""
from __future__ import annotations

import concurrent.futures
import os
import time
import uuid
from typing import Any, Callable

from .conversation_manager import DialogueManager
from .parser import failed_response
from .pipeline import KhidkiPipeline, PIPELINE_PRESETS, PipelineConfig
from .postprocess import FORBIDDEN_KEYS, apply as apply_postprocess
from .schema import make_parsed, validate_parsed
from .tenant_memory import PersistentTenantMemory
from .trainer import DEFAULT_MODEL_PATH, TrainedExtractorModel

CONTRACT_VERSION = "2.0"


class AiInferenceAdapter:
    """Contract-versioned, fault-tolerant AI adapter for Khidki backend & dashboard consumers."""

    def __init__(
        self,
        *,
        model_path: str | None = None,
        tenant_store: PersistentTenantMemory | None = None,
        timeout_ms: float = 2500.0,
        custom_safety_fn: Callable[[str, str], Any] | None = None,
    ) -> None:
        self.model_path = model_path or DEFAULT_MODEL_PATH
        self.tenant_store = tenant_store or PersistentTenantMemory()
        self.timeout_ms = float(timeout_ms)
        self.custom_safety_fn = custom_safety_fn
        self.model_load_status = "ok"
        self.model_version = "fallback-rules-only"

        self.safety_pipeline = self._init_safe_pipeline()
        self.dialogue_manager = DialogueManager(safety_pipeline=self.safety_pipeline)

    def _init_safe_pipeline(self) -> KhidkiPipeline:
        """Load trained DL pipeline safely, falling back cleanly if model artifact is missing/corrupt."""
        base = PIPELINE_PRESETS["E_hybrid_rag_star"]
        pipe = KhidkiPipeline(base, tenant_store=self.tenant_store)
        if not self.model_path or not os.path.exists(self.model_path):
            self.model_load_status = "corrupted_model_fallback"
            return pipe
        try:
            mdl = TrainedExtractorModel.load(self.model_path)
            # Smoke-verify required artifact internals before activating
            if not getattr(mdl, "heads", None) or "combustion_source" not in mdl.heads:
                raise ValueError("Corrupted model artifact: missing task heads")
            pipe.trained_model = mdl
            pipe.config = PIPELINE_PRESETS["F_trained_hybrid_rag_star"]
            self.model_version = str((getattr(mdl, "artifact", {}) or {}).get("model_version") or "khidki-dl-v11-contextual")
            self.model_load_status = "ok"
        except Exception:
            pipe.trained_model = None
            pipe.config = PipelineConfig(
                name="E_hybrid_rag_star_fallback",
                use_rag=True,
                use_star=True,
                use_trained_model=False,
                use_postprocess=True,
                use_guard=True,
            )
            self.model_version = "fallback-rules-only"
            self.model_load_status = "corrupted_model_fallback"
        return pipe

    def configure_tenant(self, tenant_id: str, *, requester_id: str, **kwargs: Any) -> dict[str, Any]:
        return self.tenant_store.configure_household(tenant_id, requester_id=requester_id, **kwargs)

    def get_tenant_profile(self, tenant_id: str, *, requester_id: str) -> dict[str, Any]:
        return self.tenant_store.read_profile(tenant_id, requester_id=requester_id)

    def _run_with_timeout(self, fn: Callable[[], Any]) -> Any:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(fn)
            return fut.result(timeout=max(0.001, self.timeout_ms / 1000.0))

    def _validate_and_coerce_custom_output(self, raw_out: Any, hid: str, text: str) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
        if not isinstance(raw_out, dict):
            raise ValueError("Malformed non-dict output from extractor")
        candidate = raw_out.get("parsed") if isinstance(raw_out.get("parsed"), dict) else raw_out
        if not isinstance(candidate, dict):
            raise ValueError("Malformed parsed payload")
        # Any forbidden output key means the raw extractor violated contract boundary
        if any(fk in candidate for fk in FORBIDDEN_KEYS):
            raise ValueError("Extractor emitted forbidden triage/advice key")
        cleaned = {k: v for k, v in candidate.items() if k not in FORBIDDEN_KEYS}
        cleaned["household_id"] = hid
        cleaned.setdefault("transcript", text)
        # Strict validation (will raise ValueError on invalid enums/ranges/missing required keys)
        validate_parsed(cleaned)
        parsed = apply_postprocess(make_parsed(**cleaned))
        validate_parsed(parsed)
        spans = list(raw_out.get("evidence_spans") or [])
        return parsed, spans, "ok"

    def infer(
        self,
        *,
        tenant_id: str,
        transcript: str | None,
        request_id: str | None = None,
        asr_confidence: float | None = None,
        include_conversation: bool = False,
        weather_alert: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute tenant-isolated AI inference returning stable backend/dashboard envelope."""
        t0 = time.perf_counter()
        hid = str(tenant_id or "UNKNOWN")
        req_id = str(request_id or f"REQ-{uuid.uuid4().hex[:12]}")
        text = str(transcript or "").strip()

        model_error_status = self.model_load_status if self.model_load_status != "ok" else "ok"
        parsed: dict[str, Any]
        evidence_spans: list[dict[str, Any]] = []
        conv_lane: dict[str, Any] | None = None

        if not text:
            parsed = apply_postprocess(failed_response(hid, transcript="", flags=["no_response"]), asr_confidence=asr_confidence)
            model_error_status = "failed_input" if model_error_status == "ok" else model_error_status
        elif self.custom_safety_fn is not None:
            try:
                raw_out = self._run_with_timeout(lambda: self.custom_safety_fn(text, hid))
                parsed, evidence_spans, custom_stat = self._validate_and_coerce_custom_output(raw_out, hid, text)
                if model_error_status == "ok":
                    model_error_status = custom_stat
            except concurrent.futures.TimeoutError:
                parsed = apply_postprocess(failed_response(hid, transcript=text), asr_confidence=asr_confidence)
                model_error_status = "timeout_fallback"
            except Exception:
                parsed = apply_postprocess(failed_response(hid, transcript=text), asr_confidence=asr_confidence)
                model_error_status = "malformed_response_fallback"
        else:
            try:
                if include_conversation:
                    dual = self._run_with_timeout(
                        lambda: self.dialogue_manager.process_turn(hid, text, asr_confidence=asr_confidence)
                    )
                    safety_res = dual["safety_lane"]
                    conv_lane = dual["conversational_lane"]
                else:
                    safety_res = self._run_with_timeout(
                        lambda: self.safety_pipeline.run_checkin(
                            hid, text, asr_confidence=asr_confidence, record_history=True
                        )
                    )
                parsed = safety_res["parsed"]
                validate_parsed(parsed)
                evidence_spans = list(safety_res.get("evidence_spans") or [])
            except concurrent.futures.TimeoutError:
                parsed = apply_postprocess(failed_response(hid, transcript=text), asr_confidence=asr_confidence)
                model_error_status = "timeout_fallback"
            except Exception:
                parsed = apply_postprocess(failed_response(hid, transcript=text), asr_confidence=asr_confidence)
                model_error_status = "malformed_response_fallback"

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        uncertain = list(parsed.get("uncertain_fields") or [])
        ext_status = str(parsed.get("extraction_status") or "partial")
        conf = float(parsed.get("confidence", 0.0))

        cold_wave = bool(weather_alert and str(weather_alert.get("severity") or weather_alert.get("alert_type") or "").upper() in ("COLD_WAVE", "SEVERE", "HIGH"))
        needs_followup = bool(
            ext_status != "complete"
            or parsed.get("symptoms_reported") is True
            or (parsed.get("combustion_source") in ("coal_brazier", "wood_fire", "charcoal", "other_combustion") and parsed.get("indoor_use") is True)
        )

        return {
            "contract_version": CONTRACT_VERSION,
            "model_version": self.model_version,
            "request_id": req_id,
            "tenant_id": hid,
            "structured_extraction": parsed,
            "confidence": conf,
            "uncertain_fields": uncertain,
            "extraction_status": ext_status,
            "evidence_spans": evidence_spans,
            "processing_latency_ms": latency_ms,
            "model_error_status": model_error_status,
            "conversational_response": conv_lane,
            "dashboard_modules": {
                "household_monitoring": {
                    "household_id": hid,
                    "combustion_source": parsed.get("combustion_source"),
                    "indoor_use": parsed.get("indoor_use"),
                    "extraction_status": ext_status,
                },
                "risk_assessment": {
                    "parsed_response": parsed,
                    "evidence_spans": evidence_spans,
                    "uncertain_fields": uncertain,
                },
                "analytics_telemetry": {
                    "model_version": self.model_version,
                    "confidence": conf,
                    "latency_ms": latency_ms,
                    "model_error_status": model_error_status,
                },
                "asha_followup_hint": {
                    "human_review_recommended": needs_followup,
                    "uncertain_count": len(uncertain),
                    "reason_codes": list(parsed.get("flags") or []),
                },
                "weather_context_hint": {
                    "cold_wave_active": cold_wave,
                    "priority_boost": "elevated_cold_wave" if cold_wave else "standard",
                    "invented_sensor_readings": False,
                },
            },
        }
