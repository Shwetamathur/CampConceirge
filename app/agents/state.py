"""Shared conversation state for the LangGraph supervisor."""
from __future__ import annotations

from typing import Optional, TypedDict


class CampState(TypedDict, total=False):
    # Full transcript as OpenAI-style dicts: {"role": ..., "content": ...}
    messages: list[dict]
    last_user: str

    # Collected child facts.
    gender: Optional[str]          # "son" | "daughter"
    age: Optional[int]
    grade: Optional[int]

    # Camp selection (current round).
    selected_camp: Optional[str]   # the camp being discussed
    camp_presented: bool           # name + summary spoken, asked "interested?"
    interest: Optional[bool]       # yes/no to "interested in this camp?"
    sessions_presented: bool       # listed open sessions, asked "which session?"
    selected_session: Optional[str]
    tuition_stated: bool           # tuition spoken, asked "register?"
    register_answer: Optional[bool]

    # Registration details (collected once, reused across rounds).
    child_name: Optional[str]
    parent_name: Optional[str]
    parent_phone: Optional[str]
    parent_email: Optional[str]
    emergency_contact: Optional[str]
    allergies: Optional[str]
    tshirt_size: Optional[str]
    pickup_dropoff: Optional[str]

    # Multi-registration bookkeeping.
    registered: list[str]          # camps already registered this call
    declined: list[str]            # camps declined this round
    asked_anything_else: bool
    anything_else_answer: Optional[bool]

    email_sent: bool
    completed: bool                # conversation reached a terminal outcome
    reply: str                     # the single utterance to speak back this turn
