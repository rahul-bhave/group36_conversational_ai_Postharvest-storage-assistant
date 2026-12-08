"""Template-based response generation. Every sentence the assistant can say lives here,
so wording is auditable and nothing is hallucinated. Checklist steps are copied from the
sample guide and shown with the id of the guide entry they come from."""
from __future__ import annotations

import datetime as dt
from typing import List, Optional

from app.nlu.durations import describe
from app.services.guide import GuideService

WELCOME = ("Hello! I'm the postharvest storage assistant (demo with a synthetic sample guide). "
           "Tell me the crop, how you will store it and for how long, and I'll build a storage checklist.")
HELP = ("Here is what I can do:\n"
        "  - build a storage checklist: I need the crop, the storage type and the planned duration\n"
        "  - warn you when the sample guide does not allow a plan, and suggest alternatives\n"
        "  - change any detail ('actually make it 3 months'), show, revise or discard your checklist\n"
        "  - answer storage questions (safe moisture, hermetic bags, curing, inspection, rodents)\n"
        "Say 'start over' to reset or 'human' for the extension helpline.")
EMERGENCY = ("This assistant cannot help in an emergency. If someone has breathed in or swallowed a fumigant "
             "or pesticide, or there is a fire, call your local emergency number (112 in India) now and move "
             "people into fresh air.")
CHEMICAL = ("I'm sorry, I can't recommend pesticides, fumigants or doses. Fumigation must be done by a licensed "
            "pest-control operator [FAQ-14]; please ask your extension officer.")
OUT_OF_SCOPE = "I can only help with postharvest storage checklists and questions from the sample storage guide."
EMPTY = "I didn't receive any text. Please type your message."
TOO_LONG = "That message is too long for me to process. Please send a shorter message (under 400 characters)."
HANDOFF = ("I'll hand this over to a person. Please call the mock extension helpline 1800-000-0136 "
           "(Mon-Sat 09:00-18:00) and quote your session id {session}.{summary}")
GOODBYE = "Thank you. Goodbye!"


def _date(iso: str) -> str:
    return dt.date.fromisoformat(iso).strftime("%a %d %b %Y")


class Nlg:
    def __init__(self, guide: GuideService):
        self.guide = guide

    # ---- prompts for missing information --------------------------------
    def ask(self, slot: str, state) -> str:
        g = self.guide
        if slot == "crop":
            return "Which crop do you want to store? (%s)" % g.crop_names()
        if slot == "storage_type":
            crop = state.slots.get("crop")
            if crop:
                names = ", ".join(g.storage_label(s) for s in g.storage_for(crop))
                return ("How will you store the %s? The guide covers %s. You can also say 'recommend'."
                        % (g.crop_label(crop).lower(), names))
            names = ", ".join(v["label"] for v in g.storage_types.values())
            return "How will you store it? (%s)" % names
        if slot == "duration":
            return "For how long do you plan to store it? For example '3 weeks', '4 months' or '90 days'."
        return "How can I help?"

    def plan_line(self, state) -> str:
        s, g = state.slots, self.guide
        return "%s in %s for %s" % (g.crop_label(s["crop"]), g.storage_label(s["storage_type"]),
                                    s["duration"]["label"])

    # ---- alternatives -----------------------------------------------------
    def option_line(self, o: dict) -> str:
        text = "%s for %s" % (self.guide.storage_label(o["storage_type"]).capitalize(), o["label"])
        if o["kind"] == "full_duration":
            return text + " (guide limit %s)" % describe(o["max_days"])
        return text + " (the longest the guide allows)"

    def options(self, offered: List[dict]) -> str:
        return "\n".join("  %d. %s" % (i + 1, self.option_line(o)) for i, o in enumerate(offered))

    def offer(self, offered: List[dict]) -> str:
        return ("Here is what the guide allows instead:\n%s\nReply with the option number, "
                "or give me a different storage type or duration." % self.options(offered))

    def not_allowed(self, state, assessment) -> str:
        s, g = state.slots, self.guide
        crop, storage = g.crop_label(s["crop"]), g.storage_label(s["storage_type"])
        if assessment.status == "unsuitable":
            head = "The sample guide does not allow storing %s in %s: %s." % (crop.lower(), storage,
                                                                              assessment.reason)
        else:
            head = ("%s keeps for at most %s in %s according to the sample guide, so %s is too long."
                    % (crop, describe(assessment.max_days), storage, s["duration"]["label"]))
        return head + " " + self.offer(assessment.options)

    def confirm(self, state, assessment) -> str:
        s, g = state.slots, self.guide
        text = ("Plan: %s. The guide allows up to %s for this, so it is within the limit."
                % (self.plan_line(state), describe(assessment.max_days)))
        warn = self.moisture_warning(state)
        if warn:
            text += "\n" + warn
        return text + "\nShall I build the checklist? (yes/no)"

    def moisture_warning(self, state) -> Optional[str]:
        s, g = state.slots, self.guide
        if s.get("moisture") is None or not s.get("crop"):
            return None
        safe = g.safe_moisture(s["crop"])
        if safe is None or s["moisture"] <= safe:
            return None
        return ("Warning: %g%% moisture is above the safe limit of %g%% for %s [FAQ-01]. The checklist will "
                "start with drying." % (s["moisture"], safe, g.crop_label(s["crop"]).lower()))

    # ---- checklist --------------------------------------------------------
    def checklist(self, record: dict, replaced: Optional[str] = None, heading: Optional[str] = None) -> str:
        g, body = self.guide, record["body"]
        head = heading or ("Your storage checklist is ready." if not replaced else
                           "Your checklist has been revised (previous checklist %s replaced)." % replaced)
        dates = body["inspection_dates"]
        shown = ", ".join(dt.date.fromisoformat(d).strftime("%d %b") for d in dates[:4])
        if len(dates) > 4:
            shown += " ... (%d inspections in total)" % len(dates)
        lines = [head,
                 "  Checklist ID: %s" % record["id"],
                 "  %s in %s for %s" % (g.crop_label(record["crop"]), g.storage_label(record["storage_type"]),
                                        describe(record["days"])),
                 "  Start: %s   Planned end: %s   Guide limit: %s" % (
                     _date(record["start_date"]), _date(body["end_date"]), describe(body["max_days"])),
                 "  Conditions: %s" % body["conditions"]]
        n = 0
        for section in body["sections"]:
            title = section["title"]
            if title == "While stored":
                title += " (inspect every %d day%s%s)" % (
                    body["inspect_every_days"], "" if body["inspect_every_days"] == 1 else "s",
                    ": " + shown if dates else "")
            lines.append(title + ":")
            for item in section["items"]:
                n += 1
                lines.append("  [ ] %d. %s [%s]" % (n, item["text"], item["id"]))
        lines.append("Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.")
        return "\n".join(lines)

    def summary(self, state) -> str:
        s, g = state.slots, self.guide
        parts = [
            "crop: %s" % (g.crop_label(s["crop"]) if s["crop"] else "not given"),
            "storage type: %s" % (g.storage_label(s["storage_type"]) if s["storage_type"] in g.storage_types
                                  else "not given"),
            "duration: %s" % (s["duration"]["label"] if s["duration"] else "not given"),
        ]
        if s.get("moisture") is not None:
            parts.append("moisture: %g%%" % s["moisture"])
        return "So far I have - " + "; ".join(parts) + "."

    # ---- validation messages --------------------------------------------
    @staticmethod
    def duration_error(err: dict) -> str:
        return {
            "zero": "The storage duration must be at least one day.",
            "too_long": "%s is longer than two years; the sample guide does not plan that far." % err["label"],
            "no_unit": "Is that %s days, weeks or months? Please include the unit." % err["label"],
            "vague": "I need a number for the duration ('%s' is too vague to check against the guide)."
                     % err["label"],
        }[err["code"]]
