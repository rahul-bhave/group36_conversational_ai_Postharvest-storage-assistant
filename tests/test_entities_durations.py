"""Unit tests - Member 2 (Tanmay): entity extraction and duration / moisture validation."""
from app.nlu import durations
from app.nlu.entities import EntityExtractor


def test_entities_normalise_surface_forms():
    ex = EntityExtractor()
    e = ex.extract("keep my chana in a godown for about ten weeks")
    assert e["crop"] == "chickpea" and e["storage_type"] == "warehouse_bags" and e["duration"]["days"] == 70
    e = ex.extract("paddy in gunny bags, 90 days, moisture is 14%")
    assert e["crop"] == "rice" and e["duration"]["days"] == 90 and e["moisture"] == 14.0


def test_entities_typos_negation_and_context():
    ex = EntityExtractor()
    assert ex.extract("tomatos in hermatic bags").items() >= {"crop": "tomato", "storage_type": "hermetic_bags"}.items()
    assert ex.extract("not a silo, hermetic bags")["storage_type"] == "hermetic_bags"
    assert "storage_type" not in ex.extract("I need a storage checklist")          # generic word, no match
    assert "crop" not in ex.extract("what is the weather today")                   # 'what' is not 'wheat'
    assert ex.extract("any", expected="storage_type")["storage_type"] == "recommend"
    assert ex.extract("any", expected="duration") == {}
    assert ex.extract("2", offering=True) == {"choice": 2}
    assert ex.extract("I want to store dragon fruit")["crop_unsupported"] == "dragon fruit"


def test_duration_parser_edges():
    assert durations.parse_duration("six weeks").days == 42
    assert durations.parse_duration("half a year").days == 180
    assert durations.parse_duration("3-4 months").days == 120            # upper bound of a range
    assert durations.parse_duration("a fortnight").days == 14
    assert durations.parse_duration("0 days").error == "zero"
    assert durations.parse_duration("5 years").error == "too_long"
    assert durations.parse_duration("a while").error == "vague"
    assert durations.parse_duration("3", expected=True).error == "no_unit"
    assert durations.parse_duration("3") is None                         # a bare number means nothing unasked
    assert durations.parse_duration("I harvested and will store it") is None   # 'and' is not 'an d'
    assert durations.describe(21) == "3 weeks (21 days)"
    assert durations.parse_moisture("60 percent")["error"] == "out_of_range"
