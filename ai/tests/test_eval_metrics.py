# -*- coding: utf-8 -*-
"""Unit tests for tools.metrics (wilson, field_accuracy, unsafe_direction_errors) and eval severity."""
from khidki_ai.eval import SEVERITY
from tools.metrics import field_accuracy, fmt, unsafe_direction_errors, wilson


def test_wilson_known_bounds():
    assert wilson(0, 0) == (0.0, 0.0)
    lo, hi = wilson(10, 10)
    assert 0.70 < lo < 0.75 and abs(hi - 1.0) < 1e-9
    assert "0/0" in fmt(0, 0)


def test_field_accuracy_and_unsafe_direction_errors():
    golds = [
        {
            "combustion_source": "coal_brazier",
            "indoor_use": True,
            "ventilation_reported": "closed",
            "occupants_at_risk": True,
            "symptoms_reported": True,
        }
    ]
    preds = [
        {
            "combustion_source": "none",
            "indoor_use": False,
            "ventilation_reported": "closed",
            "occupants_at_risk": False,
            "symptoms_reported": False,
        }
    ]
    fa = field_accuracy(golds, preds)
    assert fa["ALL"] == (1, 5)
    errs = unsafe_direction_errors(golds[0], preds[0])
    assert set(errs) == {"symptom_missed", "indoor_missed", "occupants_missed", "combustion_denied"}


def test_severity_ordering():
    assert SEVERITY["URGENT_FOLLOWUP"] > SEVERITY["RISK_REPORTED"] > SEVERITY["UNKNOWN"] > SEVERITY["NO_HAZARD_REPORTED"]
    assert SEVERITY["UNREACHABLE"] == SEVERITY["UNKNOWN"]
