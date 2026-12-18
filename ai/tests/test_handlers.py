# -*- coding: utf-8 -*-
"""Tests for Lambda deploy handlers (parser_handler and voice_handler)."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deploy"))

import parser_handler
import voice_handler
from khidki_ai.dataset import load_items
from khidki_ai.schema import validate_parsed
from khidki_rules import evaluate
from khidki_rules.guard import assert_safe_output


def test_parser_handler_loads_trained_model():
    pipe = parser_handler._get_pipeline()
    assert pipe.config.use_trained_model is True
    assert pipe.trained_model is not None


def test_parser_handler_10_e2e_scenarios_and_garbage():
    items = {it["id"]: it for it in load_items()}
    e2e_ids = ["U01", "U05", "U07", "U21", "U23", "U27", "U31", "H016", "H048", "H091"]
    for uid in e2e_ids:
        it = items[uid]
        parsed = parser_handler.lambda_handler({"household_id": uid, "transcript": it["text"]})
        validate_parsed(parsed)
        res = evaluate(parsed)
        assert_safe_output(res)
        assert res["status"] == it["expected_status"], (uid, res["status"], it["expected_status"])

    # Garbage / malformed events must never raise
    for bad in (None, "invalid", {}, {"household_id": None, "transcript": 123}):
        out = parser_handler.lambda_handler(bad)
        validate_parsed(out)
        assert out["extraction_status"] == "failed"


def test_voice_handler_actions_and_rejection(monkeypatch):
    monkeypatch.setattr(voice_handler, "synthesize_prompt", lambda pid, force=False: f"audio/prompts/{pid}.mp3")
    monkeypatch.setattr(voice_handler, "start_transcription", lambda uri: "khidki-12345678")
    monkeypatch.setattr(
        voice_handler,
        "get_transcription_status",
        lambda jn: {"state": "COMPLETED", "text": "अंगीठी बाहर है", "asr_confidence": 0.91, "job_name": jn},
    )

    assert voice_handler.lambda_handler({"action": "synthesize", "prompt_id": "Q1"}) == {"audio_key": "audio/prompts/Q1.mp3"}
    assert voice_handler.lambda_handler({"action": "start_transcription", "s3_uri": "s3://b/a.wav"}) == {"job_name": "khidki-12345678"}
    assert voice_handler.lambda_handler({"action": "get_transcription", "job_name": "khidki-12345678"})["state"] == "COMPLETED"
    assert voice_handler.lambda_handler({"action": "delete_everything"}) == {"error": "unknown_action"}
    assert voice_handler.lambda_handler(None) == {"error": "unknown_action"}
