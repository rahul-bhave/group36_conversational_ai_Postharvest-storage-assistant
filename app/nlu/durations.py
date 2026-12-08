"""Planned storage duration and moisture readings: parsing and validation.

Deterministic rules only. Everything is converted to whole days
(week = 7, month = 30, year = 365) so that the guide limits can be compared
directly, and every rejection carries a reason code the dialogue manager can explain.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from app import config

UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}
_UNIT = (r"(?P<unit>days?|d|weeks?|wks?|w|months?|mths?|mos?|mo|years?|yrs?|yr)\b")
_NUM_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
              "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "eighteen": 18,
              "twenty": 20, "thirty": 30, "forty": 40, "sixty": 60, "ninety": 90,
              "couple of": 2, "a couple of": 2, "few": 3, "a few": 3, "half a": 0.5, "half": 0.5}
_WORDS = "|".join(sorted((re.escape(w) for w in _NUM_WORDS), key=len, reverse=True))
# "3 months", "3-4 months" (upper bound is used), "six weeks", "half a year", "90d"
DURATION_RE = re.compile(r"(?<![a-z0-9.])(?:(?P<lo>\d+(?:\.\d+)?)\s*(?:-|to)\s*)?"
                         r"(?:(?P<num>\d+(?:\.\d+)?)\s*|(?P<word>%s)\s+)%s" % (_WORDS, _UNIT))
FORTNIGHT_RE = re.compile(r"\b(?:(?P<n>\d+|a|one|two|three)\s+)?fortnights?\b")
VAGUE_RE = re.compile(r"\b(a while|some time|sometime|long time|as long as possible|long term|short term|"
                      r"not sure how long|till i sell|until i sell|till prices? (rise|improve)|next season)\b")
BARE_NUMBER_RE = re.compile(r"^\s*(\d{1,4})\s*$")
MOISTURE_RE = re.compile(r"(\d{1,2}(?:\.\d+)?)\s*(?:%|percent|per cent)")


@dataclass
class DurationResult:
    days: Optional[int] = None
    label: str = ""
    error: Optional[str] = None      # zero | too_long | no_unit | vague

    def to_slot(self) -> dict:
        return {"days": self.days, "label": self.label}


def _unit_key(unit: str) -> str:
    u = unit.lower()
    if u.startswith("d"):
        return "day"
    if u.startswith("w"):
        return "week"
    if u.startswith("m"):
        return "month"
    return "year"


def describe(days: int) -> str:
    """Human-readable label: '6 months (180 days)', '3 weeks (21 days)', '10 days'."""
    if days % 365 == 0:
        n, unit = days // 365, "year"
    elif days % 30 == 0:
        n, unit = days // 30, "month"
    elif days % 7 == 0:
        n, unit = days // 7, "week"
    else:
        return "%d day%s" % (days, "" if days == 1 else "s")
    return "%d %s%s (%d days)" % (n, unit, "" if n == 1 else "s", days)


def _validate(days: float) -> DurationResult:
    days = int(round(days))
    if days <= 0:
        return DurationResult(error="zero", label="0 days")
    if days > config.MAX_DURATION_DAYS:
        return DurationResult(error="too_long", label=describe(days))
    return DurationResult(days=days, label=describe(days))


def parse_duration(text: str, expected: bool = False) -> Optional[DurationResult]:
    """Find a storage duration in ``text``. Returns None when there is none.

    ``expected`` is True when the assistant has just asked "for how long?"; only then is a
    bare number ("3") or a vague answer ("a while") reported as an error to clarify.
    """
    t = text.lower()
    m = FORTNIGHT_RE.search(t)
    if m:
        n = m.group("n")
        count = float(n) if n and n.isdigit() else _NUM_WORDS.get(n or "a", 1)
        return _validate(14 * count)
    m = DURATION_RE.search(t)
    if m:
        number = float(m.group("num")) if m.group("num") else _NUM_WORDS[m.group("word")]
        unit = _unit_key(m.group("unit"))
        if unit == "year" and number != int(number):       # "half a year" = 6 months, not 182.5 days
            number, unit = number * 12, "month"
        return _validate(number * UNIT_DAYS[unit])
    if VAGUE_RE.search(t):
        return DurationResult(error="vague", label=VAGUE_RE.search(t).group(0))
    if expected:
        bare = BARE_NUMBER_RE.match(t)
        if bare:
            return DurationResult(error="no_unit", label=bare.group(1))
    return None


def parse_moisture(text: str) -> Optional[dict]:
    """'moisture is 15%' -> {'value': 15.0} ; out-of-range readings carry an error."""
    m = MOISTURE_RE.search(text.lower())
    if not m:
        return None
    value = float(m.group(1))
    if value < 5 or value > 40:
        return {"value": value, "error": "out_of_range"}
    return {"value": value}
