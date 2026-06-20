"""Intake agent — extracts the child's gender and age from the conversation."""
from __future__ import annotations

import re

from app.agents.state import CampState
from app.data import camps

_SON_WORDS = {"son", "boy", "he", "him", "his", "male"}
_DAUGHTER_WORDS = {"daughter", "girl", "she", "her", "hers", "female"}


def _detect_gender(text: str) -> str | None:
    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & _DAUGHTER_WORDS:
        return "daughter"
    if words & _SON_WORDS:
        return "son"
    return None


def _detect_age(text: str) -> int | None:
    # Plain digits first ("she's 10").
    nums = re.findall(r"\b(\d{1,2})\b", text)
    for n in nums:
        age = int(n)
        if 3 <= age <= 18:
            return age
    # Spelled-out numbers ("ten years old").
    words = {
        "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
        "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
        "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    }
    for w, v in words.items():
        if re.search(rf"\b{w}\b", text.lower()):
            return v
    return None


def intake_node(state: CampState) -> CampState:
    """Fill in whatever gender/age the latest turn reveals, then ask for the rest."""
    text = state.get("last_user", "")

    if not state.get("gender"):
        g = _detect_gender(text)
        if g:
            state["gender"] = g

    if not state.get("age"):
        a = _detect_age(text)
        if a is not None:
            state["age"] = a

    # Ask for the first thing still missing.
    if not state.get("gender"):
        state["reply"] = (
            "Welcome to Running Brook Camps! I can help you register. "
            "First, are you registering your son or your daughter?"
        )
        return state

    if not state.get("age"):
        child = state["gender"]
        pronoun = "he" if child == "son" else "she"
        state["reply"] = f"Wonderful. And how old is {pronoun}?"
        return state

    # Both known — derive grade and hand off to the advisor.
    state["grade"] = camps.age_to_grade(int(state["age"]))
    return state
