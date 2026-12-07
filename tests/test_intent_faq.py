"""Unit tests - Member 1 (Rahul): intent classification and guide question retrieval."""
from app.nlu.intent_classifier import IntentClassifier, rule_intent
from app.services.faq import FaqRetriever


def test_intent_model_core_intents():
    clf = IntentClassifier().fit()
    for text, label in [("please discard my checklist", "discard"), ("what is hermetic storage", "faq"),
                        ("I need a storage checklist for my crop", "plan"),
                        ("let me talk to a human", "handoff"),
                        ("which pesticide should I spray", "chemical_advice")]:
        assert clf.predict(text).label == label


def test_intent_rules_for_yes_no():
    assert rule_intent("yes please").label == "affirm"
    assert rule_intent("no, a metal silo instead").label == "deny"
    assert rule_intent("wheat") is None


def test_faq_retrieval_is_grounded():
    faq = FaqRetriever()
    entry, score = faq.search("how do I keep rats out of the store")
    assert entry["id"] == "FAQ-07" and score > 0.25
    assert faq.search("tell me a joke")[0] is None
