"""Scenario tests: the five use cases (T1-T5) plus negative / edge cases (T6-T15).

Each test states the expected behaviour in its docstring; scripts/run_transcripts.py
prints the actual conversations for the report.
"""
import pytest

from app.dialogue import state as S
from tests.conftest import TODAY, say


def test_t1_step_by_step_plan(dm):
    """UC1: information given over several turns is remembered and ends in a saved checklist."""
    r = say(dm, "t1", "hi", "I want to store my harvest")
    assert "which crop" in r.text.lower()
    r = say(dm, "t1", "wheat")
    assert r.slots["crop"] == "wheat" and "how will you store" in r.text.lower()
    r = say(dm, "t1", "hermetic bags")
    assert "how long" in r.text.lower()
    r = say(dm, "t1", "6 months")
    assert r.stage == S.CONFIRMING and "within the limit" in r.text
    r = say(dm, "t1", "yes")
    assert r.stage == S.ISSUED and r.checklist_id.startswith("CHK-")
    saved = dm.checklists.get(r.checklist_id)
    assert (saved["crop"], saved["storage_type"], saved["days"]) == ("wheat", "hermetic_bags", 180)
    assert "[WH1]" in r.text and "[HB2]" in r.text and "[LT1]" in r.text       # every step cites the guide


def test_t2_one_shot_request_asks_nothing_twice(dm):
    """UC2: all three slots in one utterance; the assistant goes straight to the plan summary."""
    r = say(dm, "t2", "Store onions in a ventilated shed for 4 months")
    assert r.slots["crop"] == "onion" and r.slots["storage_type"] == "ventilated_shed"
    assert r.slots["duration"]["days"] == 120 and r.stage == S.CONFIRMING
    assert "which crop" not in r.text.lower() and "how long" not in r.text.lower()
    r = say(dm, "t2", "yes please")
    assert r.stage == S.ISSUED and len(dm.checklists.get(r.checklist_id)["body"]["inspection_dates"]) == 12


def test_t3_user_correction_updates_plan(dm):
    """UC3: a correction after the plan summary replaces the values and the plan is checked again."""
    r = say(dm, "t3", "I want to store maize", "jute bags", "3 months")
    assert r.stage == S.CONFIRMING and "jute bags in a warehouse" in r.text
    r = say(dm, "t3", "actually make it a metal silo for 5 months")
    assert "Updated storage type: jute bags in a warehouse -> a metal silo" in r.text
    assert "Updated duration: 3 months (90 days) -> 5 months (150 days)" in r.text
    assert r.slots["storage_type"] == "metal_silo" and r.stage == S.CONFIRMING
    r = say(dm, "t3", "yes")
    saved = dm.checklists.get(r.checklist_id)
    assert r.stage == S.ISSUED and (saved["storage_type"], saved["days"]) == ("metal_silo", 150)
    assert "[MS1]" in r.text and "[BG1]" not in r.text


def test_t4_plan_not_allowed_offers_alternatives(dm):
    """UC4: storage type unsuitable for the crop -> explain why and offer what the guide allows."""
    r = say(dm, "t4", "Keep potatoes in hermetic bags for 6 months")
    assert "does not allow storing potato in hermetic bags" in r.text and "needs air" in r.text
    assert r.stage == S.OFFERING and "1. Cold storage for 6 months" in r.text
    r = say(dm, "t4", "option 1")
    assert r.stage == S.CONFIRMING and r.slots["storage_type"] == "cold_storage"   # state follows the option
    r = say(dm, "t4", "yes")
    assert r.stage == S.ISSUED and dm.checklists.get(r.checklist_id)["storage_type"] == "cold_storage"


def test_t5_faq_mid_flow_then_revise_and_discard(dm):
    """UC5: a guide question does not lose the plan; revise replaces the checklist; discard needs a yes."""
    r = say(dm, "t5", "wheat in a silo", "how do I check grain moisture without a meter?")
    assert "[FAQ-02]" in r.text and "how long" in r.text.lower() and r.slots["crop"] == "wheat"
    first = say(dm, "t5", "4 months", "yes")
    assert first.stage == S.ISSUED
    r = say(dm, "t5", "change the duration to 8 months")
    assert "revise %s" % first.checklist_id in r.text and r.stage == S.CONFIRMING
    assert dm.checklists.get(first.checklist_id)["status"] == "active"      # old one kept until confirmed
    second = say(dm, "t5", "yes")
    assert second.checklist_id != first.checklist_id and "replaced" in second.text
    assert dm.checklists.get(first.checklist_id)["status"] == "superseded"
    r = say(dm, "t5", "discard my checklist")
    assert r.stage == S.DISCARD_CONFIRM
    r = say(dm, "t5", "yes")
    assert dm.checklists.get(second.checklist_id)["status"] == "discarded" and r.checklist_id is None


def test_t6_unknown_crops_then_handoff(dm):
    """Negative: crops outside the guide are refused; the third attempt hands over to a person."""
    r = say(dm, "t6", "I want to store dragon fruit")
    assert "not covered by the sample guide" in r.text and "attempt 1 of 3" in r.text
    r = say(dm, "t6", "quinoa")
    assert "attempt 2 of 3" in r.text and r.slots["crop"] is None
    r = say(dm, "t6", "sugarcane")
    assert "helpline" in r.text and r.slots["crop"] is None and dm.checklists.all() == []


def test_t7_unsuitable_and_too_long_plans_are_never_saved(dm):
    """Negative: a plan the guide does not allow cannot be confirmed with 'yes'."""
    r = say(dm, "t7", "tomatoes in a metal silo for 1 week")
    assert r.stage == S.OFFERING and "does not allow" in r.text
    r = say(dm, "t7", "yes")                                   # two options on screen: 'yes' is not a choice
    assert r.stage == S.OFFERING and dm.checklists.all() == []
    r = say(dm, "t7b", "apples in cold storage for 10 months")
    assert r.stage == S.OFFERING and "at most 6 months" in r.text and dm.checklists.all() == []


@pytest.mark.parametrize("text,fragment", [
    ("a while", "too vague"),
    ("3", "days, weeks or months"),
    ("0 days", "at least one day"),
    ("5 years", "longer than two years"),
])
def test_t8_invalid_durations_are_rejected(dm, text, fragment):
    """Edge: vague, unit-less, zero and over-long durations are refused with a specific reason."""
    say(dm, "t8", "chickpea", "hermetic bags")
    r = say(dm, "t8", text)
    assert fragment in r.text and r.slots["duration"] is None and r.stage == S.COLLECTING


def test_t9_moisture_reading_above_safe_limit(dm):
    """Edge: a moisture reading above the guide limit adds a warning and a drying step."""
    r = say(dm, "t9", "store wheat in hermetic bags for 6 months, moisture is 15%")
    assert r.stage == S.CONFIRMING and "above the safe limit of 12%" in r.text
    r = say(dm, "t9", "yes")
    first = dm.checklists.get(r.checklist_id)["body"]["sections"][0]["items"][0]
    assert first["id"] == "MC1" and "[MC1]" in r.text
    r = say(dm, "t9b", "store wheat in hermetic bags for 6 months, moisture is 11%", "yes")
    assert "[MC1]" not in r.text
    r = say(dm, "t9c", "wheat, moisture is 80%")
    assert "doesn't look right" in r.text and r.slots["moisture"] is None


def test_t10_out_of_scope_chemical_advice_emergency_and_noise(dm):
    """Negative: out-of-scope, pesticide advice, emergencies and noise never change the plan."""
    say(dm, "t10", "maize", "silo")
    r = say(dm, "t10", "what is the weather today")
    assert "only help with postharvest storage" in r.text
    r = say(dm, "t10", "which pesticide should I use on my grain")
    assert "can't recommend pesticides" in r.text and "[FAQ-14]" in r.text
    r = say(dm, "t10", "someone inhaled the fumigant")
    assert "emergency" in r.text
    r = say(dm, "t10", "   ")
    assert "didn't receive any text" in r.text
    r = say(dm, "t10", "asdf qwer zxcv")
    assert "didn't understand" in r.text
    r = say(dm, "t10", "x" * 500)
    assert "too long" in r.text
    assert r.slots["crop"] == "maize" and r.slots["storage_type"] == "metal_silo" and r.slots["duration"] is None


def test_t11_sessions_are_isolated_and_a_second_plan_is_possible(dm):
    """Edge: one session cannot discard another session's checklist; a new crop starts a new plan."""
    a = say(dm, "a", "rice in gunny bags for 2 months", "yes")
    b = say(dm, "b", "rice in gunny bags for 2 months", "yes")
    assert a.checklist_id != b.checklist_id
    assert dm.checklists.discard(a.checklist_id, "b") is False
    assert dm.checklists.get(a.checklist_id)["status"] == "active"
    r = say(dm, "a", "now I want to store apples")
    assert "stays saved" in r.text and r.slots["crop"] == "apple" and r.slots["duration"] is None
    r = say(dm, "a", "cold storage for 3 months", "yes")
    assert r.stage == S.ISSUED and [c["status"] for c in dm.checklists.for_session("a")] == ["active", "active"]


def test_t12_state_survives_a_restart(dm, tmp_path):
    """Persistence: a new DialogueManager on the same database resumes the conversation."""
    from app.dialogue.manager import DialogueManager
    say(dm, "t12", "potato", "cold storage")
    again = DialogueManager(db_path=str(tmp_path / "test.db"), clock=lambda: TODAY)
    r = say(again, "t12", "5 months")
    assert r.stage == S.CONFIRMING and r.slots["crop"] == "potato" and r.slots["storage_type"] == "cold_storage"


def test_t13_statement_with_details_is_not_answered_as_a_question(dm):
    """Regression: a statement that names a crop fills slots; a real question gets a guide answer."""
    r = say(dm, "t13", "Keep potatoes in a cold room for 5 months")
    assert r.slots["crop"] == "potato" and r.stage == S.CONFIRMING and "[FAQ-" not in r.text
    r = say(dm, "t13b", "why do potatoes turn green?")
    assert "[FAQ-09]" in r.text and r.slots["crop"] is None


def test_t14_generic_answer_applies_only_to_the_pending_slot(dm):
    """Edge: 'any' picks a storage type only when that was the question; it is not a duration."""
    r = say(dm, "t14", "chickpea", "any")
    assert r.slots["storage_type"] == "hermetic_bags" and "longest-keeping option" in r.text
    r = say(dm, "t14", "whatever")
    assert r.slots["duration"] is None and r.slots["storage_type"] == "hermetic_bags"
    r = say(dm, "t14b", "store wheat and rice in a godown for a month")
    assert r.slots["crop"] == "rice" and "One checklist covers one crop" in r.text


@pytest.mark.xfail(reason="Known defect D-01: only the first unit of a compound duration is read", strict=True)
def test_t15_compound_duration(dm):
    """Unsuccessful scenario: '2 months and 2 weeks' should be 74 days, but 60 days is stored."""
    r = say(dm, "t15", "onion", "shed", "2 months and 2 weeks")
    assert r.slots["duration"]["days"] == 74
