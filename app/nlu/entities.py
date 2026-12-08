"""Rule-based entity extraction: crop, storage type, planned duration, moisture reading, option choice.

Design: a gazetteer (built from data/vocab.json) for the closed vocabularies, regular
expressions for durations and moisture readings, and RapidFuzz edit-distance matching as a
typo-tolerant fallback. Every value is normalised to a canonical key so the dialogue
manager never deals with surface forms.
"""
from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process

from app import config
from app.nlu import durations
from app.nlu.preprocess import normalise, tokens

NEGATORS = ("not", "instead of", "rather than", "except", "other than", "from", "no")
ORDINALS = {"first": 1, "1st": 1, "one": 1, "second": 2, "2nd": 2, "two": 2, "third": 3, "3rd": 3, "three": 3}
# "Don't mind" answers only make sense for the slot that was just asked for.
GENERIC_ANY = re.compile(r"\b(no preference|does not matter|do not mind|whichever|either|up to you|you decide|"
                         r"you choose|any|anything|whatever|not sure|do not know|recommend|suggest|best one|"
                         r"what do you suggest)\b")
# "store dragon fruit for ..." -> candidate crop name that the gazetteer did not recognise
CROP_CANDIDATE = re.compile(r"\b(?:store|storing|keep|keeping|preserve|stock)\s+(?:my |some |the |our )?"
                            r"([a-z]+(?: [a-z]+)?)")
NOT_A_CROP = {"it", "them", "this", "that", "these", "those", "my", "crop", "crops", "produce", "harvest",
              "grain", "grains", "things", "something", "food", "stuff", "everything", "for", "in", "at",
              "safely", "properly", "long", "what", "harvested", "anything", "seed", "seeds", "vegetables",
              "fruit", "fruits", "pulses", "well", "better", "here", "there", "now", "and", "the", "some",
              "using", "with", "until", "till", "a", "an", "is", "was", "i", "you", "we", "how", "to",
              "status", "plan", "summary", "checklist", "human", "options", "option", "change", "discard",
              "cancel", "back", "nothing", "none", "thanks", "thank", "please", "okay", "hello", "hi",
              "help", "bye", "stop", "quit", "exit", "next", "more", "why", "who", "when", "where"}
FUZZY_CUTOFF = 84


class EntityExtractor:
    def __init__(self, vocab_path=None):
        path = vocab_path or (config.DATA_DIR / "vocab.json")
        data = json.loads(open(path, encoding="utf-8").read())
        self.crop_terms = self._terms(data["crops"])
        self.storage_terms = self._terms(data["storage_types"])
        self.unsupported = sorted(data.get("unsupported_crops", []), key=len, reverse=True)
        self._mentions: List[str] = []

    @staticmethod
    def _terms(section: dict) -> List[Tuple[str, str]]:
        """[(surface form, canonical key)] longest first so 'hermetic bags' beats 'bags'."""
        pairs = [(syn.lower(), key) for key, spec in section.items() for syn in spec["synonyms"]]
        return sorted(pairs, key=lambda p: len(p[0]), reverse=True)

    # ---- gazetteer matching ---------------------------------------------
    @staticmethod
    def _negated(text: str, start: int) -> bool:
        before = text[max(0, start - 16):start].rstrip()
        before = re.sub(r"\b(a|an|the|my)$", "", before).rstrip()
        return any(re.search(r"\b%s$" % re.escape(neg), before) for neg in NEGATORS)

    def _gazetteer(self, text: str, terms: List[Tuple[str, str]], generic: set) -> Optional[str]:
        hits, taken = [], []
        self._mentions = []
        for surface, key in terms:
            for m in re.finditer(r"\b%s\b" % re.escape(surface), text):
                if any(m.start() < e and m.end() > s for s, e in taken):
                    continue                       # inside a longer match already found
                taken.append((m.start(), m.end()))
                hits.append((m.start(), key, self._negated(text, m.start())))
        positive = sorted(h for h in hits if not h[2])
        self._mentions = list(dict.fromkeys(h[1] for h in positive))     # distinct values, in order
        if positive:
            return positive[-1][1]                 # last non-negated mention wins ("from X to Y")
        if hits:
            return None                            # only negated mentions: nothing to set
        return self._fuzzy(text, terms, generic)

    @staticmethod
    def _fuzzy(text: str, terms: List[Tuple[str, str]], generic: set) -> Optional[str]:
        """Typo-tolerant fallback. Single tokens are compared with single-word surface forms and
        bigrams with two-word forms, so a generic word ("bags", "storage") cannot match a longer
        synonym ("hermetic bags", "cold storage") by accident."""
        toks = tokens(text)
        best = None
        for n in (1, 2):
            grams = [" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)]
            grams = [g for g in grams if len(g) >= 5 and g not in generic]
            choices = {s: k for s, k in terms if len(s.split()) == n and len(s) >= 5 and s not in generic}
            if not choices:
                continue
            for gram in grams:
                match = process.extractOne(gram, list(choices), scorer=fuzz.ratio, score_cutoff=FUZZY_CUTOFF)
                if match and (best is None or match[1] > best[1]):
                    best = (choices[match[0]], match[1])
        return best[0] if best else None

    # ---- public API -----------------------------------------------------
    def extract(self, text: str, expected: Optional[str] = None, offering: bool = False) -> Dict[str, object]:
        """Return a dict of entities found in ``text``.

        ``expected`` is the slot the assistant just asked for; it lets short answers ("any",
        "3", "dragon fruit") be interpreted in context. ``offering`` is True while numbered
        alternatives are on screen, so that "2" means option 2.
        """
        t = normalise(text)
        ents: Dict[str, object] = {}

        # 1. moisture reading (removed from the text so its number is not read as a duration)
        rest = t
        moisture = durations.parse_moisture(t)
        if moisture:
            ents["moisture_error" if "error" in moisture else "moisture"] = moisture["value"]
            rest = durations.MOISTURE_RE.sub(" ", t)

        # 2. crop
        crop = self._gazetteer(rest, self.crop_terms, {"grain", "seeds", "crops"})
        if crop:
            ents["crop"] = crop
            if len(self._mentions) > 1 and not re.search(r"\b(instead|rather|change|switch|make it)\b", rest):
                ents["crop_multiple"] = self._mentions      # "wheat and rice": one checklist per crop
        else:
            unknown, sure = self._unknown_crop(rest, expected)
            if unknown:
                # "crop_guess" is a weak signal (a short reply to "which crop?"); the dialogue
                # manager uses it only when the intent classifier has no better explanation.
                ents["crop_unsupported" if sure else "crop_guess"] = unknown

        # 3. storage type
        storage = self._gazetteer(rest, self.storage_terms, {"storage", "store", "bags", "sacks", "sealed"})
        if storage:
            ents["storage_type"] = storage
        elif expected == "storage_type" and GENERIC_ANY.search(rest):
            ents["storage_type"] = "recommend"     # resolved by the dialogue manager from the guide

        # 4. option choice (only meaningful while alternatives are on screen)
        if offering:
            choice = self._choice(rest)
            if choice is not None:
                ents["choice"] = choice

        # 5. planned duration
        if not ("choice" in ents and re.fullmatch(r"\s*\d\s*", rest)):      # a bare "2" is a choice
            res = durations.parse_duration(rest, expected=expected == "duration")
            if res is not None:
                if res.error:
                    ents["duration_error"] = {"code": res.error, "label": res.label}
                else:
                    ents["duration"] = res.to_slot()
        return ents

    def _unknown_crop(self, text: str, expected: Optional[str]) -> Tuple[Optional[str], bool]:
        """Returns (name, sure). ``sure`` is True for a listed unsupported crop or 'store <name>'."""
        for term in self.unsupported:
            if re.search(r"\b%s\b" % re.escape(term), text):
                return term, True
        m = CROP_CANDIDATE.search(text)
        if m:
            words = m.group(1).split()
            if words[0] not in NOT_A_CROP:
                return " ".join(w for w in words if w not in NOT_A_CROP), True
        if expected == "crop":
            words = tokens(text)
            if 1 <= len(words) <= 2 and all(w.isalpha() and w not in NOT_A_CROP for w in words) \
                    and not GENERIC_ANY.search(text):
                return " ".join(words), False
        return None, False

    @staticmethod
    def _choice(text: str) -> Optional[int]:
        t = text.strip(" .!")
        if re.fullmatch(r"\d", t):
            return int(t)
        m = re.search(r"\b(?:option|number|no\.?|choice)\s*#?\s*(\d)\b", t)
        if m:
            return int(m.group(1))
        if "last" in t.split():
            return -1
        m = re.search(r"\b(first|1st|second|2nd|third|3rd)\b", t)
        if m:
            return ORDINALS[m.group(1)]
        m = re.search(r"\b(?:the|take|pick|choose)\s+(one|two|three)\b", t)
        if m:
            return ORDINALS[m.group(1)]
        return None
