"""Dialogue state: everything the assistant remembers about one conversation."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

# Stages of the task (a small finite-state machine)
COLLECTING = "collecting"            # still gathering crop / storage type / duration
OFFERING = "offering"                # the plan is not allowed by the guide; alternatives are on screen
CONFIRMING = "confirming"            # plan is allowed; waiting for yes/no before building
ISSUED = "issued"                    # checklist built and saved
DISCARD_CONFIRM = "discard_confirm"  # asked "really discard?"
ENDED = "ended"

REQUIRED_SLOTS = ("crop", "storage_type", "duration")


def empty_slots() -> Dict[str, object]:
    return {"crop": None, "storage_type": None, "duration": None, "moisture": None}


@dataclass
class DialogueState:
    session_id: str
    stage: str = COLLECTING
    slots: Dict[str, object] = field(default_factory=empty_slots)
    pending_slot: Optional[str] = None         # the slot the last prompt asked for
    offered: List[dict] = field(default_factory=list)   # alternatives shown to the user
    checklist_id: Optional[str] = None         # the active checklist of this conversation
    revise_of: Optional[str] = None            # checklist being revised (stays active until replaced)
    unknown_crop_attempts: int = 0
    fallback_count: int = 0
    turn: int = 0
    history: List[dict] = field(default_factory=list)

    def missing(self) -> List[str]:
        return [s for s in REQUIRED_SLOTS if self.slots.get(s) is None]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueState":
        return cls(**data)
