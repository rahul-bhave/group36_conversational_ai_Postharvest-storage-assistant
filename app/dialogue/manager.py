"""Dialogue manager: the policy that turns (state, intent, entities) into the next action.

It is a frame-based (slot-filling) manager layered on a small finite-state machine:

    COLLECTING -> CONFIRMING -> ISSUED          (plan allowed by the guide)
         |  ^         ^            |
         v  |         |            +--> revise / discard / new plan
       OFFERING ------+                         (plan not allowed: alternatives)

Each turn:  preprocess -> NLU (intent + entities) -> global commands -> stage rules
            -> slot updates and validation -> next best action -> template response.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from app import config
from app.dialogue.state import (COLLECTING, CONFIRMING, DISCARD_CONFIRM, ENDED, ISSUED, OFFERING,
                                DialogueState, empty_slots)
from app.dialogue.store import SessionStore
from app.nlg import templates as T
from app.nlu.durations import describe
from app.nlu.entities import EntityExtractor
from app.nlu.intent_classifier import IntentClassifier
from app.nlu.preprocess import normalise
from app.services.checklists import ChecklistError, ChecklistStore
from app.services.faq import FaqRetriever
from app.services.guide import OK, GuideService

EMERGENCY_RE = re.compile(r"\b(emergency|can not breathe|difficulty breathing|inhaled|breathed in|swallowed|"
                          r"poisoned|poisoning|unconscious|collapsed|on fire|caught fire)\b")
STRONG = ("crop", "crop_unsupported", "storage_type", "choice")
ANSWER_OVERRIDE = 0.60     # below this confidence, an utterance carrying task entities is an answer
COMMAND_THRESHOLD = 0.50   # state-changing commands need at least this confidence
INFO_LABELS = ("faq", "out_of_scope", "greet", "help", "chemical_advice", "status")
COMMANDS = ("goodbye", "restart", "handoff", "discard", "revise")
QUESTION_RE = re.compile(r"^(do|does|is|are|which|where|what|how|when|why|can i|could i|should i|will)\b")
TASK_ENTITIES = STRONG + ("duration", "duration_error", "moisture", "moisture_error")


@dataclass
class Reply:
    text: str
    stage: str
    slots: Dict[str, object]
    intent: str
    confidence: float
    entities: Dict[str, object] = field(default_factory=dict)
    trace: List[str] = field(default_factory=list)   # policy decisions, shown in --debug mode
    checklist_id: Optional[str] = None


class DialogueManager:
    def __init__(self, db_path: str = config.DB_PATH, clock: Callable[[], dt.date] = config.today):
        self.clock = clock
        self.checklists = ChecklistStore(db_path)
        self.store = SessionStore(db_path)
        self.guide = GuideService()
        self.faq = FaqRetriever()
        self.extractor = EntityExtractor()
        self.classifier = IntentClassifier().fit()
        self.nlg = T.Nlg(self.guide)

    # ------------------------------------------------------------------ #
    # public entry point
    # ------------------------------------------------------------------ #
    def handle(self, session_id: str, text: str) -> Reply:
        state = self.store.load(session_id) or DialogueState(session_id)
        if state.stage == ENDED:                       # a new message after goodbye starts afresh
            state = DialogueState(session_id)
        today = self.clock()
        trace: List[str] = []
        raw = text if isinstance(text, str) else ""

        if not raw.strip():
            trace.append("guard:empty_input")
            return self._finish(state, raw, T.EMPTY + " " + self._next_step(state, today, trace),
                                "empty", 0.0, {}, trace)
        if len(raw) > config.MAX_MESSAGE_CHARS:
            return self._finish(state, raw[:60] + "...", T.TOO_LONG, "too_long", 0.0, {},
                                trace + ["guard:too_long"])

        clean = normalise(raw)
        ents = self.extractor.extract(clean, expected=state.pending_slot, offering=state.stage == OFFERING)
        intent = self.classifier.predict(clean)
        label = self._resolve_label(intent, ents, state, clean, trace)

        out = self._policy(state, clean, label, intent.confidence, ents, today, trace)
        return self._finish(state, raw, out, label, intent.confidence, ents, trace)

    def _resolve_label(self, intent, ents: dict, state: DialogueState, clean: str, trace: List[str]) -> str:
        """Combine the classifier output with context. Thresholds are asymmetric on purpose:
        the costlier a wrong guess, the more confidence the model needs."""
        label, conf = intent.label, intent.confidence
        if intent.source == "rule":
            ents.pop("crop_guess", None)               # "yes" is never a crop name
            return label
        guess = ents.pop("crop_guess", None)           # weak signal: a short reply to "which crop?"
        fallback_label = "inform" if ents else "unknown"
        if label == "faq":
            is_question = bool(QUESTION_RE.match(clean)) or clean.endswith("?")
            if is_question and conf >= 0.20:
                return label                   # a question stays a question even if it names a crop
            if ents:                           # a statement carrying task details is not a question
                trace.append("nlu:statement_with_entities(faq %.2f)->inform" % conf)
                return "inform"
        if conf < config.INTENT_THRESHOLD:
            if guess and not ents:             # nothing else explains the reply: treat it as a crop name
                ents["crop_unsupported"] = guess
                fallback_label = "inform"
            trace.append("nlu:low_confidence(%s %.2f)->%s" % (label, conf, fallback_label))
            return fallback_label
        if label in COMMANDS and conf < COMMAND_THRESHOLD:
            # goodbye / restart / discard / revise / handoff change or end the task: never on a weak guess
            trace.append("nlu:command_needs_confidence(%s %.2f)->%s" % (label, conf, fallback_label))
            return fallback_label
        if (conf < ANSWER_OVERRIDE and label not in ("plan", "revise", "discard", "more_options")
                and (ents or self._answers_prompt(state.pending_slot, ents))):
            # Context beats a lukewarm classifier: "3 months" right after "For how long?" is an answer.
            trace.append("nlu:task_entities(%s %.2f)->inform" % (label, conf))
            return "inform"
        return label

    @staticmethod
    def _answers_prompt(pending: Optional[str], ents: dict) -> bool:
        """True when the utterance contains a value (valid or not) for the slot just asked for."""
        related = {"crop": ("crop", "crop_unsupported"), "storage_type": ("storage_type",),
                   "duration": ("duration", "duration_error")}
        return any(k in ents for k in related.get(pending or "", ()))

    def reset(self, session_id: str) -> None:
        self.store.delete(session_id)

    # ------------------------------------------------------------------ #
    # policy
    # ------------------------------------------------------------------ #
    def _policy(self, state: DialogueState, clean: str, label: str, conf: float, ents: dict,
                today: dt.date, trace: List[str]) -> str:
        nlg = self.nlg
        strong = any(k in ents for k in STRONG)
        has_task_ents = any(k in ents for k in TASK_ENTITIES)
        notes: List[str] = []

        # 1. safety and global commands -----------------------------------
        if EMERGENCY_RE.search(clean):
            trace.append("policy:emergency")
            return T.EMERGENCY
        if label == "goodbye":
            trace.append("policy:goodbye")
            state.stage = ENDED
            if state.checklist_id:
                return "%s Your checklist %s stays saved." % (T.GOODBYE, state.checklist_id)
            return T.GOODBYE
        if label == "restart":
            trace.append("policy:restart")
            self._clear(state)
            return "Okay, I've cleared everything. " + self._next_step(state, today, trace)
        if label == "handoff":
            trace.append("policy:handoff")
            return self._handoff(state)
        if label == "help":
            trace.append("policy:help")
            return T.HELP + "\n" + self._next_step(state, today, trace)
        if label == "chemical_advice":
            trace.append("policy:refuse_chemical_advice")
            return T.CHEMICAL + " " + self._next_step(state, today, trace)
        if label == "status":
            trace.append("policy:status")
            if state.checklist_id and not state.revise_of:
                return nlg.checklist(self.checklists.get(state.checklist_id),
                                     heading="Here is your current checklist.")
            return nlg.summary(state) + "\n" + self._next_step(state, today, trace)

        # 2. discarding a checklist ---------------------------------------
        if state.stage == DISCARD_CONFIRM:
            if label == "affirm":
                trace.append("policy:discard_confirmed")
                old = state.checklist_id
                self.checklists.discard(old, state.session_id)
                self._clear(state)
                return ("Checklist %s has been discarded. Say 'plan' to build a new one, or 'bye' to finish."
                        % old)
            if label == "deny":
                trace.append("policy:discard_aborted")
                state.stage = ISSUED
                return "No problem - checklist %s is unchanged." % state.checklist_id
            return "Please answer yes or no: do you want to discard checklist %s?" % state.checklist_id
        if label == "discard":
            target = state.checklist_id or state.revise_of
            if target:
                trace.append("policy:ask_discard_confirmation")
                state.checklist_id, state.revise_of, state.stage = target, None, DISCARD_CONFIRM
                return "Do you want to discard checklist %s (%s)? (yes/no)" % (target, nlg.plan_line(state))
            trace.append("policy:discard_request")
            self._clear(state)
            return "There is no saved checklist, so I've discarded the plan in progress. " \
                   + self._next_step(state, today, trace)

        # 3. revising an issued checklist, or starting another plan --------
        if state.stage == ISSUED and (label in ("revise", "plan") or has_task_ents):
            new_crop = ents.get("crop")
            if label != "revise" and (label == "plan" and not has_task_ents
                                      or new_crop and new_crop != state.slots["crop"]):
                trace.append("policy:new_plan")
                notes.append("Starting a new plan. Checklist %s stays saved." % state.checklist_id)
                self._clear(state)
            else:
                trace.append("policy:revise_start")
                state.revise_of, state.checklist_id, state.stage = state.checklist_id, None, COLLECTING
                notes.append("Okay, let's revise %s. It stays active until you confirm the new plan."
                             % state.revise_of)
                if not has_task_ents:
                    state.pending_slot = None
                    return notes[0] + " What would you like to change - the crop, the storage type or the duration?"
        elif label == "revise" and not state.revise_of:
            notes.append("You don't have a saved checklist to revise yet.")

        # 4. questions and out-of-scope -------------------------------------
        if label == "faq":
            entry, score = self.faq.search(clean)
            trace.append("policy:faq(score=%.2f)" % score)
            if entry:
                return "%s [%s]\n%s" % (entry["answer"], entry["id"], self._next_step(state, today, trace))
            if not has_task_ents:
                return self._fallback(state, today, trace)
        if label == "out_of_scope" and not strong:
            trace.append("policy:out_of_scope")
            return T.OUT_OF_SCOPE + " " + self._next_step(state, today, trace)

        # 5. stage-specific handling --------------------------------------
        if state.stage == CONFIRMING and not has_task_ents:
            if label == "affirm":
                return self._build(state, today, trace)
            if label in ("deny", "more_options"):
                trace.append("policy:plan_rejected")
                return ("Okay, I won't build it yet. Tell me what to change (crop, storage type or duration), "
                        "or say 'start over'.")
        if state.stage == OFFERING:
            picked = self._pick(state, ents)
            if picked == "out_of_range":
                return "Please choose a number between 1 and %d.\n%s" % (len(state.offered),
                                                                         nlg.options(state.offered))
            if picked is None and label == "affirm" and len(state.offered) == 1:
                picked = state.offered[0]
            if picked is not None:
                trace.append("policy:option_selected")
                state.slots["storage_type"] = picked["storage_type"]
                state.slots["duration"] = {"days": picked["days"], "label": picked["label"]}
                state.offered = []
                return self._next_step(state, today, trace)
            if label in ("more_options", "deny", "affirm") and not has_task_ents:
                trace.append("policy:no_more_options")
                lead = "Which option would you like?" if label == "affirm" else \
                    "Those are all the options the guide gives for this crop."
                return "%s\n%s\nYou can also give me a different storage type, duration or crop." % (
                    lead, nlg.options(state.offered))

        # 6. slot filling: apply and validate what the user told us --------
        changed, blocked = self._apply_entities(state, ents, notes, trace)
        if blocked:
            return " ".join(notes)
        if changed and state.stage in (OFFERING, CONFIRMING):
            trace.append("policy:correction_invalidates_plan")
            state.offered, state.stage = [], COLLECTING

        if not changed and not notes:
            if label == "greet":
                trace.append("policy:greet")
                return T.WELCOME + "\n" + self._next_step(state, today, trace)
            if label == "plan":
                trace.append("policy:start_plan")
                return "Sure, let's plan the storage. " + self._next_step(state, today, trace)
            if label == "deny":
                return "Okay. " + self._next_step(state, today, trace)
            if label == "affirm" and state.stage == COLLECTING:
                return self._next_step(state, today, trace)
            if has_task_ents:                       # user repeated a value we already hold
                trace.append("policy:no_change")
                return "I already have that noted. " + self._next_step(state, today, trace)
            return self._fallback(state, today, trace)

        nxt = self._next_step(state, today, trace)
        return (" ".join(notes) + ("\n" if notes else "") + nxt).strip()

    # ------------------------------------------------------------------ #
    # slot updates and validation
    # ------------------------------------------------------------------ #
    def _apply_entities(self, state: DialogueState, ents: dict, notes: List[str],
                        trace: List[str]) -> Tuple[bool, bool]:
        """Returns (state_changed, blocked). ``blocked`` means the reply is final (hand-off)."""
        s, g = state.slots, self.guide
        changed = False

        if "crop" in ents:
            state.unknown_crop_attempts = 0
            if ents["crop"] != s["crop"]:
                if s["crop"]:
                    notes.append("Updated crop: %s -> %s." % (g.crop_label(s["crop"]), g.crop_label(ents["crop"])))
                s["crop"] = ents["crop"]
                changed = True
            if "crop_multiple" in ents:
                trace.append("validate:crop=several")
                notes.append("One checklist covers one crop, so I'll plan for %s. You can build another "
                             "checklist for %s afterwards."
                             % (g.crop_label(ents["crop"]).lower(),
                                " and ".join(g.crop_label(c).lower() for c in ents["crop_multiple"]
                                             if c != ents["crop"])))
        elif "crop_unsupported" in ents:
            trace.append("validate:crop=not_in_guide")
            state.unknown_crop_attempts += 1
            notes.append("Sorry, '%s' is not covered by the sample guide. I can build checklists for: %s."
                         % (ents["crop_unsupported"], g.crop_names()))
            if state.unknown_crop_attempts >= config.MAX_CROP_ATTEMPTS:
                state.unknown_crop_attempts = 0
                notes.append("I couldn't match a crop after %d attempts. %s"
                             % (config.MAX_CROP_ATTEMPTS, self._handoff(state)))
                return changed, True
            notes.append("(attempt %d of %d)" % (state.unknown_crop_attempts, config.MAX_CROP_ATTEMPTS))

        if "storage_type" in ents and ents["storage_type"] != s["storage_type"]:
            new = ents["storage_type"]
            if new == "recommend" and s["storage_type"]:
                pass                                   # "any" does not overwrite a choice already made
            else:
                if s["storage_type"] in g.storage_types and new in g.storage_types:
                    notes.append("Updated storage type: %s -> %s."
                                 % (g.storage_label(s["storage_type"]), g.storage_label(new)))
                s["storage_type"] = new
                changed = True

        if "duration_error" in ents:
            trace.append("validate:duration=%s" % ents["duration_error"]["code"])
            notes.append(self.nlg.duration_error(ents["duration_error"]))
        elif "duration" in ents:
            new, old = ents["duration"], s["duration"]
            if not old or old["days"] != new["days"]:
                if old:
                    notes.append("Updated duration: %s -> %s." % (old["label"], new["label"]))
                s["duration"] = new
                changed = True

        if "moisture_error" in ents:
            trace.append("validate:moisture=out_of_range")
            notes.append("A moisture reading of %g%% doesn't look right; grain moisture is normally between "
                         "5%% and 40%%." % ents["moisture_error"])
        elif "moisture" in ents and ents["moisture"] != s["moisture"]:
            s["moisture"] = ents["moisture"]
            changed = True
            trace.append("state:moisture_noted")
        if changed:
            trace.append("state:slots_updated")
        return changed, False

    # ------------------------------------------------------------------ #
    # actions
    # ------------------------------------------------------------------ #
    def _next_step(self, state: DialogueState, today: dt.date, trace: List[str]) -> str:
        """Next best action given the state: ask for a missing slot, check the plan against the
        guide, or (re)show what is waiting for an answer."""
        s, g = state.slots, self.guide
        if state.stage == ISSUED:
            state.pending_slot = None
            return "Is there anything else I can help with?"
        if state.stage == OFFERING and state.offered:
            return self.nlg.offer(state.offered)
        if s["storage_type"] == "recommend" and s["crop"]:       # "you choose": take the longest-keeping
            s["storage_type"] = g.recommend(s["crop"])
            trace.append("policy:recommend_storage(%s)" % s["storage_type"])
            lead = "The guide's longest-keeping option for %s is %s, so I'll plan for that.\n" % (
                g.crop_label(s["crop"]).lower(), g.storage_label(s["storage_type"]))
        else:
            lead = ""
        missing = state.missing()
        if missing:
            state.stage, state.pending_slot = COLLECTING, missing[0]
            trace.append("action:ask(%s)" % missing[0])
            return lead + self.nlg.ask(missing[0], state)
        state.pending_slot = None
        return lead + self._assess(state, trace)

    def _assess(self, state: DialogueState, trace: List[str]) -> str:
        """Check the complete plan against the guide."""
        s = state.slots
        a = self.guide.assess(s["crop"], s["storage_type"], s["duration"]["days"])
        trace.append("validate:plan=%s" % a.status)
        if a.status == OK:
            state.stage, state.offered = CONFIRMING, []
            trace.append("action:confirm_plan")
            return self.nlg.confirm(state, a)
        state.stage, state.offered = OFFERING, a.options
        trace.append("action:offer_alternatives(%s)" % ",".join(o["kind"] for o in a.options))
        return self.nlg.not_allowed(state, a)

    @staticmethod
    def _pick(state: DialogueState, ents: dict):
        """Resolve 'option 2' / 'the last one' against the alternatives on screen."""
        if "choice" not in ents:
            return None
        n = ents["choice"]
        if n == -1:
            return state.offered[-1]
        if 1 <= n <= len(state.offered):
            return state.offered[n - 1]
        return "out_of_range"

    def _build(self, state: DialogueState, today: dt.date, trace: List[str]) -> str:
        s = state.slots
        days = s["duration"]["days"]
        a = self.guide.assess(s["crop"], s["storage_type"], days)       # re-validate right before saving
        if a.status != OK:
            trace.append("action:build_failed(%s)" % a.status)
            return self._assess(state, trace)
        body = self.guide.build_items(s["crop"], s["storage_type"], days, today, s.get("moisture"))
        replaced = state.revise_of
        try:
            checklist_id = self.checklists.create(state.session_id, s["crop"], s["storage_type"], days,
                                                  today.isoformat(), body, s.get("moisture"), replaces=replaced)
        except ChecklistError as exc:
            trace.append("action:build_failed(%s)" % exc)
            state.revise_of, replaced = None, None
            checklist_id = self.checklists.create(state.session_id, s["crop"], s["storage_type"], days,
                                                  today.isoformat(), body, s.get("moisture"))
        trace.append("action:checklist_issued(%s)" % checklist_id)
        state.checklist_id, state.revise_of = checklist_id, None
        state.stage, state.offered, state.pending_slot = ISSUED, [], None
        return self.nlg.checklist(self.checklists.get(checklist_id), replaced)

    def _handoff(self, state: DialogueState) -> str:
        have = any(v for v in state.slots.values())
        summary = ("\nDetails to quote - " + self.nlg.summary(state)[len("So far I have - "):]) if have else ""
        return T.HANDOFF.format(session=state.session_id, summary=summary)

    def _fallback(self, state: DialogueState, today: dt.date, trace: List[str]) -> str:
        state.fallback_count += 1
        trace.append("policy:fallback(%d)" % state.fallback_count)
        nxt = self._next_step(state, today, trace)
        if state.fallback_count == 1:
            return "Sorry, I didn't understand that. " + nxt
        if state.fallback_count == 2:
            return "I still didn't get that. You can say 'help' to see what I can do.\n" + nxt
        return ("I'm having trouble understanding. Say 'human' for the helpline, 'start over' to reset, "
                "or answer this:\n" + nxt)

    @staticmethod
    def _clear(state: DialogueState) -> None:
        """Reset the task but keep the session id, turn counter and history."""
        state.stage, state.slots = COLLECTING, empty_slots()
        state.pending_slot, state.offered = None, []
        state.checklist_id, state.revise_of, state.unknown_crop_attempts = None, None, 0

    def _finish(self, state: DialogueState, user_text: str, out: str, label: str, conf: float,
                ents: dict, trace: List[str]) -> Reply:
        if not any(t.startswith("policy:fallback") for t in trace):
            state.fallback_count = 0
        state.turn += 1
        state.history.append({"turn": state.turn, "user": user_text, "assistant": out, "intent": label,
                              "confidence": round(conf, 3), "stage": state.stage})
        state.history = state.history[-50:]
        self.store.save(state)
        return Reply(text=out, stage=state.stage, slots=dict(state.slots), intent=label,
                     confidence=round(conf, 3), entities=ents, trace=trace, checklist_id=state.checklist_id)
