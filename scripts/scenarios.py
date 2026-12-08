"""Scripted conversations shared by the transcript generator and the evaluation script.

``check`` receives (final_reply, dialogue_manager) and returns True when the scenario's
success criterion from the report (D1 use-case table / D4 test table) is met.
"""
from __future__ import annotations


def _active(dm, session):
    return dm.checklists.for_session(session, "active")


def _statuses(dm, session):
    return [c["status"] for c in dm.checklists.for_session(session)]


SCENARIOS = [
    {"id": "UC1", "title": "Step-by-step plan (context carried across turns)",
     "turns": ["hi", "I want to store my harvest", "wheat", "hermetic bags", "6 months", "yes"],
     "check": lambda r, dm: r.stage == "issued" and dm.checklists.get(r.checklist_id)["days"] == 180
     and dm.checklists.get(r.checklist_id)["storage_type"] == "hermetic_bags"},
    {"id": "UC2", "title": "One-shot request; nothing is asked twice",
     "turns": ["Store onions in a ventilated shed for 4 months", "yes please"],
     "check": lambda r, dm: r.stage == "issued" and dm.checklists.get(r.checklist_id)["crop"] == "onion"
     and len(dm.checklists.get(r.checklist_id)["body"]["inspection_dates"]) == 12},
    {"id": "UC3", "title": "User correction after the plan was summarised",
     "turns": ["I want to store maize", "jute bags", "3 months",
               "actually make it a metal silo for 5 months", "yes"],
     "check": lambda r, dm: r.stage == "issued" and dm.checklists.get(r.checklist_id)["storage_type"] == "metal_silo"
     and dm.checklists.get(r.checklist_id)["days"] == 150},
    {"id": "UC4", "title": "Plan not allowed by the guide; alternatives offered and accepted",
     "turns": ["Keep potatoes in hermetic bags for 6 months", "option 1", "yes"],
     "check": lambda r, dm: r.stage == "issued" and dm.checklists.get(r.checklist_id)["storage_type"] == "cold_storage"
     and dm.checklists.get(r.checklist_id)["days"] == 180},
    {"id": "UC5", "title": "Guide question mid-flow, then revise and discard",
     "turns": ["wheat in a silo", "how do I check grain moisture without a meter?", "4 months", "yes",
               "change the duration to 8 months", "yes", "show my checklist", "discard my checklist", "yes", "bye"],
     "check": lambda r, dm: r.stage == "ended" and _statuses(dm, "UC5") == ["superseded", "discarded"]},
    {"id": "N1", "title": "Negative: crops outside the guide, then hand-off",
     "turns": ["I want to store dragon fruit", "quinoa", "sugarcane"],
     "check": lambda r, dm: "helpline" in r.text and r.slots["crop"] is None and not dm.checklists.all()},
    {"id": "N2", "title": "Negative: invalid durations, out-of-scope, chemical advice and nonsense input",
     "turns": ["chickpea", "any", "a while", "3", "0 days", "5 years", "what is the weather today",
               "which pesticide should I use on my grain", "asdf qwer zxcv", ""],
     "check": lambda r, dm: r.stage == "collecting" and r.slots["duration"] is None
     and r.slots["crop"] == "chickpea" and r.slots["storage_type"] == "hermetic_bags" and not dm.checklists.all()},
    {"id": "N3", "title": "Edge: duration beyond the guide limit; high moisture reading",
     "turns": ["I have tomatoes for cold storage for 2 months", "more options", "1", "no",
               "start over", "store wheat, moisture is 15%", "recommend", "6 months", "yes"],
     "check": lambda r, dm: r.stage == "issued"
     and dm.checklists.get(r.checklist_id)["body"]["sections"][0]["items"][0]["id"] == "MC1"},
]
