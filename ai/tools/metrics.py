# -*- coding: utf-8 -*-
"""Metric helpers. ALWAYS report k/n with denominator + Wilson 95% interval (small-n honesty)."""
import math
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))
def fmt(k, n):
    if n == 0: return "n/a (0/0)"
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100*k/n:.1f}%, 95% CI {100*lo:.1f}-{100*hi:.1f})"
def confusion(pairs, labels):
    """pairs: iterable of (expected, predicted) -> dict[expected][predicted] counts"""
    m = {a: {b: 0 for b in labels} for a in labels}
    for e, p in pairs: m[e][p] += 1
    return m
FIELDS = ["combustion_source", "indoor_use", "ventilation_reported", "occupants_at_risk", "symptoms_reported"]
def field_accuracy(gold_list, pred_list):
    """Per-field exact-match counts. Returns {field: (correct, total)} plus 'ALL'. null==null counts as correct."""
    res = {f: [0, 0] for f in FIELDS}
    for g, p in zip(gold_list, pred_list):
        for f in FIELDS:
            res[f][1] += 1; res[f][0] += (g.get(f) == p.get(f))
    out = {f: tuple(v) for f, v in res.items()}
    out["ALL"] = (sum(v[0] for v in out.values()), sum(v[1] for v in out.values()))
    return out
def unsafe_direction_errors(gold, pred):
    """Errors that make a household look LESS risky than gold: the dangerous direction."""
    errs = []
    if gold.get("symptoms_reported") is True and pred.get("symptoms_reported") is not True: errs.append("symptom_missed")
    if gold.get("indoor_use") is True and pred.get("indoor_use") is not True: errs.append("indoor_missed")
    if gold.get("occupants_at_risk") is True and pred.get("occupants_at_risk") is not True: errs.append("occupants_missed")
    if gold.get("combustion_source") in ("coal_brazier","wood_fire","charcoal","other_combustion") and pred.get("combustion_source") in ("none","electric_heater"): errs.append("combustion_denied")
    return errs
