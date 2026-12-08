"""The sample storage guide: what the guide allows, what it suggests instead, and the
checklist items for a crop, storage type and planned duration.

Everything here is a lookup in data/storage_guide.json. The service never invents a
step: each checklist item carries the id of the guide entry it was copied from.
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app import config
from app.nlu.durations import describe

OK, TOO_LONG, UNSUITABLE = "ok", "too_long", "unsuitable"


@dataclass
class Assessment:
    status: str                       # ok | too_long | unsuitable
    max_days: Optional[int] = None    # guide limit for this crop in this storage type
    reason: str = ""                  # why the storage type is unsuitable
    options: List[dict] = field(default_factory=list)   # alternatives, best first


class GuideService:
    def __init__(self, path=None):
        path = path or (config.DATA_DIR / "storage_guide.json")
        g = json.loads(open(path, encoding="utf-8").read())
        self.crops: Dict[str, dict] = g["crops"]
        self.storage_types: Dict[str, dict] = g["storage_types"]
        self.rules: Dict[str, dict] = g["rules"]
        self._unsuitable = g["unsuitable"]
        self._long_term = g["long_term"]
        self._moisture_step = g["moisture_step"]
        self.long_storage_days = g["long_storage_days"]

    # ---- labels -----------------------------------------------------------
    def crop_label(self, crop: str) -> str:
        return self.crops[crop]["label"]

    def storage_label(self, storage: str) -> str:
        return self.storage_types[storage]["label"]

    def crop_names(self) -> str:
        return ", ".join(c["label"] for c in self.crops.values())

    def storage_for(self, crop: str) -> List[str]:
        """Storage types the guide covers for this crop, longest-keeping first."""
        return sorted(self.rules[crop], key=lambda s: -self.rules[crop][s]["max_days"])

    def recommend(self, crop: str) -> str:
        return self.storage_for(crop)[0]

    def safe_moisture(self, crop: str) -> Optional[float]:
        return self.crops[crop]["safe_moisture_pct"]

    # ---- feasibility ------------------------------------------------------
    def assess(self, crop: str, storage: str, days: int) -> Assessment:
        rule = self.rules[crop].get(storage)
        if rule is None:
            group = "grain_pulse" if self.crops[crop]["group"] in ("grain", "pulse") else "perishable"
            reason = self._unsuitable[group].get(storage, "the sample guide has no entry for this combination")
            return Assessment(UNSUITABLE, reason=reason, options=self._alternatives(crop, storage, days))
        if days > rule["max_days"]:
            return Assessment(TOO_LONG, max_days=rule["max_days"], options=self._alternatives(crop, storage, days))
        return Assessment(OK, max_days=rule["max_days"])

    def _alternatives(self, crop: str, storage: str, days: int) -> List[dict]:
        """Relax one thing at a time: first another storage type that allows the full duration,
        then the requested storage type for its maximum, then other types for their maximum."""
        full, capped = [], []
        for st in self.storage_for(crop):
            limit = self.rules[crop][st]["max_days"]
            if st != storage and limit >= days:
                full.append(self._option(st, days, limit, "full_duration"))
            elif limit < days:
                capped.append(self._option(st, limit, limit, "same_storage_shorter" if st == storage
                                           else "other_storage_shorter"))
        capped.sort(key=lambda o: (o["storage_type"] != storage, -o["days"]))
        return (full + capped)[:3]

    def _option(self, storage: str, days: int, limit: int, kind: str) -> dict:
        return {"storage_type": storage, "days": days, "label": describe(days), "max_days": limit, "kind": kind}

    # ---- checklist --------------------------------------------------------
    def build_items(self, crop: str, storage: str, days: int, start: dt.date,
                    moisture: Optional[float] = None) -> dict:
        """Assemble the checklist. Returns sections of {id, text} items plus the plan facts."""
        c, st, rule = self.crops[crop], self.storage_types[storage], self.rules[crop][storage]
        item = lambda pair: {"id": pair[0], "text": pair[1]}            # noqa: E731
        before = [item(p) for p in c["prepare"]]
        safe = c["safe_moisture_pct"]
        if moisture is not None and safe is not None and moisture > safe:
            before.insert(0, {"id": self._moisture_step[0],
                              "text": "%s Your reading: %g%%; safe limit for %s: %g%%."
                                      % (self._moisture_step[1], moisture, c["label"].lower(), safe)})
        every = rule["inspect_every_days"]
        inspections = [start + dt.timedelta(days=d) for d in range(every, days + 1, every)]
        during = [item(p) for p in c["watch"]] + [item(p) for p in st["routine"]]
        if days > self.long_storage_days:                               # longer plans get record keeping
            during += [item(p) for p in self._long_term]
        return {
            "conditions": rule["conditions"], "max_days": rule["max_days"], "inspect_every_days": every,
            "inspection_dates": [d.isoformat() for d in inspections],
            "end_date": (start + dt.timedelta(days=days)).isoformat(),
            "sections": [
                {"title": "Before storing", "items": before},
                {"title": "Setting up the storage", "items": [item(p) for p in st["setup"]]},
                {"title": "While stored", "items": during},
                {"title": "Before taking out", "items": [item(p) for p in c["finish"]]},
            ],
        }
