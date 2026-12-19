import json, os, sys
from tools import validate_dataset as v
def test_dataset_valid():
    items = v.load(); assert len(items) >= 400
    assert v.check(items) == []
def test_core_ids_present():
    ids = {i["id"] for i in v.load()}; assert all(f"U{n:02d}" in ids for n in range(1, 32))
def test_split_both_nonempty():
    it = v.load(); assert sum(i["split"] == "test" for i in it) > 100 and sum(i["split"] == "tune" for i in it) > 100
