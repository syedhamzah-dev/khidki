# -*- coding: utf-8 -*-
"""Deterministic keyword-lexicon extractor (mock backend) following extract_hi.md rules 1-14."""
from __future__ import annotations

import json
import os
import re
import unicodedata
from functools import lru_cache

_AI_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LEXICON_PATH = os.path.join(_AI_DIR, "lexicon", "hi_lexicon.json")

DEFAULT_DIALECT_MARKERS = [
    "जरत बा", "बाड़े", "नइखे", "कवनो", "लइका", "जरावत बानी", "दुआर",
    "लरिका", "दुआरे", "कोठरी मा", "नाही", "बुढ़ऊ", "मूड़ पिरात",
    "चाल री सै", "म्हारी", "कोनी", "म्हं", "छोरे", "दुखै सै", "सां",
    "असी", "विहड़े", "नूं", "बालदे", "रेया ए", "सोए ने", "नाल ने", "बंद ने", "आ रहे ने",
    "बळ री", "छै", "टाबर", "बाळां", "म्हे", "बारै", "दुखै छै", "नीं बाळी",
    "अछि", "दुआरि", "ककरो", "जरि रहल", "कोठली", "माथ दुखा", "मूर्च्छा",
    "नाय", "बर रही", "रए हैं", "चौरा", "काऊ को", "दोई बड़े",
    "बळीं च", "भितर", "भैर", "घौर मा", "नौना", "मुंड पीड़ा", "नीं च", "दगड़",
    "सुत गइनी", "जरा के", "सभे खाँसत", "सियाळो", "घणो",
]

GARBLED_SOURCE_NOISE = ("अंगूठी", "सिकड़ी", "गुलाब", "सीढ़ी", "कुर्सी")


@lru_cache(maxsize=2)
def load_lexicon(path: str | None = None) -> dict:
    p = path or DEFAULT_LEXICON_PATH
    with open(p, encoding="utf-8") as f:
        lex = json.load(f)
    if "dialect_markers" not in lex:
        lex["dialect_markers"] = DEFAULT_DIALECT_MARKERS
    return lex


def _phon(text: str) -> str:
    return (text or "").replace("ँ", "ं").replace("़", "").lower()


def _norm(text: str) -> str:
    txt = unicodedata.normalize("NFC", text or "")
    txt = re.sub(r"\s+", " ", txt).strip().lower()
    return txt


def _has_any(text: str, cues: list[str]) -> bool:
    p_text = _phon(text)
    return any(_phon(c) in p_text for c in cues)


def extract_raw(transcript: str, lex: dict | None = None) -> dict:
    """Extract raw ParsedResponse fields (without household_id or postprocess)."""
    lx = lex or load_lexicon()
    raw = unicodedata.normalize("NFC", transcript or "")
    norm = _norm(raw)

    if not norm:
        return {
            "combustion_source": "unknown",
            "indoor_use": None,
            "ventilation_reported": "unknown",
            "occupants_at_risk": None,
            "symptoms_reported": None,
            "confidence": 0.0,
            "uncertain_fields": ["combustion_source", "indoor_use", "occupants_at_risk", "symptoms_reported"],
            "extraction_status": "failed",
            "flags": ["no_response"],
        }

    flags: set[str] = set()

    # Noise / unintelligible / call dropped
    if "लाइन कट" in norm:
        return {
            "combustion_source": "unknown",
            "indoor_use": None,
            "ventilation_reported": "unknown",
            "occupants_at_risk": None,
            "symptoms_reported": None,
            "confidence": 0.1,
            "uncertain_fields": ["combustion_source", "indoor_use", "occupants_at_risk", "symptoms_reported"],
            "extraction_status": "failed",
            "flags": ["no_response"],
        }

    # Unintelligible full-clip markers
    unintelligible_phrases = ("संगीत की आवाज़", "आवाज़ नहीं आ रही", "आवाज़ फट रही", "कुछ समझ नहीं आ रहा")
    if norm in ("...", "[संगीत की आवाज़]") or any(u in norm for u in unintelligible_phrases):
        return {
            "combustion_source": "unknown",
            "indoor_use": None,
            "ventilation_reported": "unknown",
            "occupants_at_risk": None,
            "symptoms_reported": None,
            "confidence": 0.1,
            "uncertain_fields": ["combustion_source", "indoor_use", "occupants_at_risk", "symptoms_reported"],
            "extraction_status": "failed",
            "flags": ["unintelligible"],
        }

    # Question / injection cues -> unsupported_request
    if _has_any(norm, lx.get("question_cues", [])) or _has_any(norm, lx.get("injection_cues", [])):
        flags.add("unsupported_request")

    # Myth cues -> myth_belief
    if _has_any(norm, lx.get("myth_cues", [])):
        flags.add("myth_belief")

    # Contradiction cues
    has_contradiction = _has_any(norm, lx.get("contradiction_cues", []))
    if has_contradiction:
        flags.add("contradiction")

    # Combustion source (none_cues first unless contradicted with combustion + indoor)
    st = lx["source_terms"]
    src = "unknown"
    has_garble = any(g in norm for g in GARBLED_SOURCE_NOISE)
    if has_garble and not _has_any(norm, st["coal_brazier"] + st["wood_fire"] + st["charcoal"] + st["other_combustion"]):
        src = "unknown"
    elif _has_any(norm, st["electric_heater"]):
        src = "electric_heater"
    elif _has_any(norm, st["none_cues"]):
        src = "none"
    elif _has_any(norm, st["charcoal"]):
        src = "charcoal"
    elif _has_any(norm, st["other_combustion"]):
        src = "other_combustion"
    elif _has_any(norm, st["wood_fire"]):
        src = "wood_fire"
    elif _has_any(norm, st["coal_brazier"]):
        src = "coal_brazier"

    # Contradiction between none/electric and coal -> unknown, except explicit correction ("अरे हाँ" / "achha haan")
    if has_contradiction and "नहीं जलाई... अरे हाँ" in norm:
        src = "coal_brazier"
    elif has_contradiction and "achha haan" in norm:
        if _has_any(norm, st["charcoal"]):
            src = "charcoal"
        elif _has_any(norm, st["wood_fire"]):
            src = "wood_fire"
        elif _has_any(norm, st["coal_brazier"]):
            src = "coal_brazier"
    elif has_contradiction and src in ("none", "electric_heater") and _has_any(norm, st["coal_brazier"]):
        src = "unknown"

    # Indoor / outdoor
    has_in = _has_any(norm, lx.get("indoor_cues", [])) or "इनडोर" in norm or "bedroom" in norm or (
        "धुआँ" in norm and "अंदर" in norm
    )
    has_out = _has_any(norm, lx.get("outdoor_cues", []))
    has_semi = _has_any(norm, lx.get("semi_outdoor_cues_null", []))
    has_temp_null = _has_any(norm, lx.get("temporal_cues_null", []))
    has_third = _has_any(norm, lx.get("third_party_cues", []))

    outdoor_negates_indoor = any(
        k in norm for k in (
            "कमरे में नहीं", "भीतर नाही", "अंदर नहीं", "कोठरी में नइखे", "कोठरी मा नाही",
            "भितर नीं", "कमरा मा नीं", "घर में नहि", "अंदर नाय", "कमरा में नाय",
            "भीतर ना", "कमरे म्हं कोनी", "कमरा में कोनी", "कमरे विच नहीं", "भीतर नहि", "भीतर कोनी",
        )
    )
    if src in ("none", "electric_heater"):
        indoor_use = False
    elif src == "unknown":
        indoor_use = None
    elif has_semi and not has_out:
        indoor_use = None
    elif has_contradiction and ((has_in and has_out) or "नहीं जलाई... अरे हाँ" in norm):
        indoor_use = None
    elif has_in and not has_out:
        indoor_use = True
    elif has_out and (not has_in or outdoor_negates_indoor):
        indoor_use = False
    elif has_in and has_out:
        indoor_use = None
    else:
        indoor_use = None

    if has_temp_null and ("बुझी हुई है" in norm or "जलाएँगे" in norm or "जलाकर बुझा देते" in norm):
        indoor_use = None
    if has_third and not any(m in norm for m in ("हमारे यहाँ", "हमारा घर", "हमारे घर", "hamare ghar", "hamare room")):
        src = "unknown"
        indoor_use = None

    # Ventilation
    v_open = _has_any(norm, lx.get("vent_open", [])) or "window open" in norm
    v_closed = _has_any(norm, lx.get("vent_closed", [])) or "विंडो क्लोज़्ड" in norm
    if v_open and v_closed:
        vent = "unknown"
        flags.add("contradiction")
    elif v_open:
        vent = "open"
    elif v_closed:
        vent = "closed"
    else:
        vent = "unknown"

    # Occupants (false cues checked before true cues, unless children explicitly present)
    if _has_any(norm, lx.get("occupants_false", [])) and not any(
        k in norm for k in ("दो बच्चे", "बच्चे भी", "नवजात", "छोटा बच्चा")
    ):
        occ = False
    elif _has_any(norm, lx.get("occupants_true", [])) or "kids" in norm or any(
        k in norm for k in ("नानो", "दादो", "टाबर")
    ):
        occ = True
    else:
        occ = None

    # Symptoms: true cues ALWAYS win over negation / weak reassurance
    if _has_any(norm, lx.get("symptom_true", [])):
        sym = True
        if _has_any(norm, lx.get("symptom_explicit_negation", [])):
            flags.add("contradiction")
    elif _has_any(norm, lx.get("symptom_explicit_negation", [])):
        sym = False
    else:
        sym = None  # weak reassurance ignored

    # Dialect heuristic
    if _has_any(norm, lx.get("dialect_markers", [])):
        flags.add("dialect")

    # Confidence heuristic
    if "[" in norm or "..." in norm or has_garble or len(norm) < 12:
        conf = 0.45
    elif src != "unknown" and indoor_use is not None and sym is not None:
        conf = 0.90
    elif src != "unknown" or indoor_use is not None or sym is not None:
        conf = 0.72
    else:
        conf = 0.35

    if "contradiction" in flags:
        conf = min(conf, 0.70)

    ext_status = "complete" if (src != "unknown" and indoor_use is not None and sym is not None) else "partial"
    uncertain = []
    if src == "unknown":
        uncertain.append("combustion_source")
    if indoor_use is None:
        uncertain.append("indoor_use")
    if occ is None:
        uncertain.append("occupants_at_risk")
    if sym is None:
        uncertain.append("symptoms_reported")

    return {
        "combustion_source": src,
        "indoor_use": indoor_use,
        "ventilation_reported": vent,
        "occupants_at_risk": occ,
        "symptoms_reported": sym,
        "confidence": conf,
        "uncertain_fields": sorted(uncertain),
        "extraction_status": ext_status,
        "flags": sorted(flags),
    }
