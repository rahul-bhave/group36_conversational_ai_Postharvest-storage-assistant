"""Unit tests - Member 3 (Mayank): sample guide lookups and checklist persistence."""
import datetime as dt

import pytest

from app.services.checklists import ChecklistError, ChecklistStore
from app.services.guide import GuideService

TODAY = dt.date(2026, 12, 1)


def test_guide_assessment_and_alternatives():
    g = GuideService()
    assert g.assess("wheat", "hermetic_bags", 180).status == "ok"
    late = g.assess("maize", "warehouse_bags", 150)
    assert late.status == "too_long" and late.max_days == 90
    assert [(o["storage_type"], o["days"], o["kind"]) for o in late.options] == [
        ("hermetic_bags", 150, "full_duration"), ("metal_silo", 150, "full_duration"),
        ("warehouse_bags", 90, "same_storage_shorter")]
    bad = g.assess("potato", "hermetic_bags", 180)
    assert bad.status == "unsuitable" and "needs air" in bad.reason
    assert bad.options[0]["storage_type"] == "cold_storage" and bad.options[0]["days"] == 180
    assert g.recommend("onion") == "cold_storage"


def test_checklist_items_are_deterministic_and_cited():
    g = GuideService()
    a = g.build_items("wheat", "hermetic_bags", 180, TODAY)
    assert a == g.build_items("wheat", "hermetic_bags", 180, TODAY)
    ids = [i["id"] for s in a["sections"] for i in s["items"]]
    assert ids == ["WH1", "WH2", "WH3", "HB1", "HB2", "HB3", "WH4", "HB4", "HB5", "LT1", "LT2", "WH5"]
    assert a["inspection_dates"][0] == "2026-12-31" and len(a["inspection_dates"]) == 6
    short = g.build_items("wheat", "hermetic_bags", 30, TODAY, moisture=15)
    short_ids = [i["id"] for s in short["sections"] for i in s["items"]]
    assert short_ids[0] == "MC1" and "LT1" not in short_ids          # drying step added; no long-term steps


def test_checklist_store_replace_and_discard():
    g, store = GuideService(), ChecklistStore(":memory:")
    body = g.build_items("rice", "metal_silo", 60, TODAY)
    first = store.create("s1", "rice", "metal_silo", 60, TODAY.isoformat(), body)
    assert first == "CHK-1001" and store.get(first)["status"] == "active"
    with pytest.raises(ChecklistError):                     # another session cannot replace it
        store.create("s2", "rice", "metal_silo", 90, TODAY.isoformat(), body, replaces=first)
    assert store.all()[0]["status"] == "active" and len(store.all()) == 1      # rolled back, nothing saved
    second = store.create("s1", "rice", "metal_silo", 90, TODAY.isoformat(), body, replaces=first)
    assert store.get(first)["status"] == "superseded" and store.get(second)["replaces"] == first
    assert store.discard(second, "s2") is False and store.discard(second, "s1") is True
    assert store.discard(second, "s1") is False and store.for_session("s1", "active") == []
    with pytest.raises(ChecklistError):
        store.create("s1", "rice", "metal_silo", 0, TODAY.isoformat(), body)
