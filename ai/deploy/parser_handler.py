# -*- coding: utf-8 -*-
"""AWS Lambda handler for Khidki parser (uses winning E_hybrid_rag_star pipeline, never raises)."""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from khidki_ai.parser import failed_response
from khidki_ai.pipeline import KhidkiPipeline, PIPELINE_PRESETS, PipelineConfig


@lru_cache(maxsize=1)
def _get_pipeline() -> KhidkiPipeline:
    backend = "bedrock" if (os.getenv("PARSER_BACKEND", "mock").lower() == "bedrock" and os.getenv("BEDROCK_MODEL_ID")) else "local"
    base = PIPELINE_PRESETS["F_trained_hybrid_rag_star"]
    cfg = PipelineConfig(
        name=base.name,
        use_rag=base.use_rag,
        use_star=base.use_star,
        use_trained_model=base.use_trained_model,
        use_postprocess=base.use_postprocess,
        use_guard=base.use_guard,
        backend=backend,
        top_k=base.top_k,
        conf_threshold=float(os.getenv("CONF_THRESHOLD") or base.conf_threshold),
    )
    return KhidkiPipeline(cfg)


def lambda_handler(event: dict[str, Any] | None, context: Any = None) -> dict[str, Any]:
    """HTTP-agnostic parser Lambda entrypoint returning exact ParsedResponse dict."""
    hid = "UNKNOWN"
    transcript = ""
    try:
        if not isinstance(event, dict):
            return failed_response(hid, transcript="")
        hid = str(event.get("household_id") or "UNKNOWN")
        transcript = event.get("transcript")
        if transcript is not None and not isinstance(transcript, str):
            return failed_response(hid, transcript="")
        turns = event.get("turns")
        if turns is not None and not isinstance(turns, list):
            return failed_response(hid, transcript=str(transcript or ""))
        if not transcript and not turns:
            return failed_response(hid, transcript="", flags=["no_response"])
        asr_conf = event.get("asr_confidence")
        res = _get_pipeline().run_checkin(
            hid,
            transcript or "",
            turns=turns,
            asr_confidence=float(asr_conf) if asr_conf is not None else None,
            record_history=True,
        )
        return res["parsed"]
    except Exception:
        return failed_response(hid, transcript=str(transcript or ""))
