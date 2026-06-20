"""LangGraph supervisor for the multi-camp, multi-registration guided flow.

Per round: offer eligible camps -> present one -> "interested?" -> sessions ->
tuition -> "register?" -> collect details (once) -> send email -> "anything else?".
Saying no to a camp re-offers the others; saying yes to "anything else" starts a
fresh round (excluding camps already registered).

The ElevenLabs Custom LLM re-sends the whole transcript each turn, so ``hydrate``
replays it: assistant marker phrases reveal which question was last asked, and the
following parent reply is parsed in that context.
"""
from __future__ import annotations

import re
import sys

from langgraph.graph import END, StateGraph

from app.agents import intake
from app.agents.flow import (
    DETAIL_FIELDS,
    anything_else_reask_node,
    details_node,
    interest_reask_node,
    offer_camps_node,
    present_camp_node,
    register_reask_node,
    sessions_node,
    tuition_node,
)
from app.agents.intake import intake_node
from app.agents.registration import decline_node, email_node
from app.agents.state import CampState
from app.data import camps

# Punctuation-free assistant-turn markers.
_M_OFFER = "would you like to hear about"
_M_INTEREST = "interested in this camp"
_M_SESSION = "which session would you like"
_M_REGISTER = "go ahead and register"
_M_ANYTHING = "anything else you'd like to register"
_M_EMAILED = "send the registration email"

_YES = {"yes", "yeah", "yep", "sure", "ok", "okay", "please", "absolutely",
        "definitely", "register", "sign", "go", "correct", "yup", "interested"}
_NO = {"no", "nope", "not", "nah", "later", "skip", "don't", "dont", "stop", "nothing"}


def _yes_no(text: str) -> bool | None:
    words = set(re.findall(r"[a-z']+", text.lower()))
    if words & _NO:
        return False
    if words & _YES:
        return True
    return None


def _blank_round(state: CampState) -> None:
    """Reset camp-specific fields for a new registration round (keeps child/parent)."""
    state["selected_camp"] = None
    state["camp_presented"] = False
    state["interest"] = None
    state["sessions_presented"] = False
    state["selected_session"] = None
    state["tuition_stated"] = False
    state["register_answer"] = None
    state["asked_anything_else"] = False
    state["anything_else_answer"] = None
    state["declined"] = []


def hydrate(messages: list[dict]) -> CampState:
    state: CampState = {
        "messages": messages, "last_user": "",
        "gender": None, "age": None, "grade": None,
        "selected_camp": None, "camp_presented": False, "interest": None,
        "sessions_presented": False, "selected_session": None,
        "tuition_stated": False, "register_answer": None,
        "child_name": None, "parent_name": None, "parent_phone": None, "allergies": None,
        "registered": [], "declined": [],
        "asked_anything_else": False, "anything_else_answer": None,
        "email_sent": False, "completed": False, "reply": "",
    }
    detail_markers = {marker: key for key, _q, marker in DETAIL_FIELDS}

    last_marker: str | None = None
    for m in messages:
        role = m.get("role")
        content = m.get("content") or ""
        low = content.lower()

        if role == "assistant":
            if "son or your daughter" in low:
                last_marker = "gender"
            elif "how old" in low:
                last_marker = "age"
            elif _M_OFFER in low:
                last_marker = "offer"
            elif _M_INTEREST in low:
                last_marker = "interest"
                state["camp_presented"] = True
            elif _M_SESSION in low:
                last_marker = "session"
                state["sessions_presented"] = True
            elif _M_REGISTER in low:
                last_marker = "register"
                state["tuition_stated"] = True
            else:
                hit = next((mk for mk in detail_markers if mk in low), None)
                if hit:
                    last_marker = f"detail:{detail_markers[hit]}"
            if _M_ANYTHING in low:
                last_marker = "anything_else"
                state["asked_anything_else"] = True
            # Record the camp once its email confirmation appears.
            if _M_EMAILED in low and state["selected_camp"] and \
                    state["selected_camp"] not in state["registered"]:
                state["registered"].append(state["selected_camp"])
                state["email_sent"] = True

        elif role == "user":
            state["last_user"] = content
            if not state["gender"]:
                g = intake._detect_gender(content)
                if g:
                    state["gender"] = g
            if state["age"] is None:
                a = intake._detect_age(content)
                if a is not None:
                    state["age"] = a
                    state["grade"] = camps.age_to_grade(a)

            if last_marker == "offer" and state["grade"] is not None:
                chosen = camps.match_program_choice(int(state["grade"]), content)
                if chosen and chosen.name not in state["registered"] \
                        and chosen.name not in state["declined"]:
                    state["selected_camp"] = chosen.name
            elif last_marker == "interest":
                ans = _yes_no(content)
                state["interest"] = ans
                if ans is False and state["selected_camp"]:
                    state["declined"].append(state["selected_camp"])
                    state["selected_camp"] = None
                    state["camp_presented"] = False
                    state["interest"] = None
            elif last_marker == "session" and state["grade"] is not None:
                _, sp = camps.subprogram_by_name(state["selected_camp"]) \
                    if state["selected_camp"] else camps.primary_program(int(state["grade"]))
                if sp:
                    match = camps.match_session(sp, content)
                    if match:
                        state["selected_session"] = match
            elif last_marker == "register":
                state["register_answer"] = _yes_no(content)
            elif last_marker and last_marker.startswith("detail:"):
                key = last_marker.split(":", 1)[1]
                state[key] = _clean_detail(key, content)
            elif last_marker == "anything_else":
                ans = _yes_no(content)
                state["anything_else_answer"] = ans
                if ans is True:
                    _blank_round(state)
                elif ans is False:
                    state["completed"] = True

    if state["grade"] is not None and not state["selected_camp"] \
            and not state["asked_anything_else"]:
        # Exactly one eligible (and none registered/declined) -> no menu needed.
        choices = camps.eligible_program_choices(int(state["grade"]))
        remaining = [c for c in choices if c[1].name not in state["registered"]
                     and c[1].name not in state["declined"]]
        if len(remaining) == 1:
            state["selected_camp"] = remaining[0][1].name
    return state


_NAME_PREFIXES = re.compile(
    r"^(his name is|her name is|my name is|the name is|name is|it'?s|i'?m|"
    r"i am|this is|he'?s|she'?s|call (?:him|her))\s+",
    re.IGNORECASE,
)


def _clean_detail(key: str, content: str) -> str:
    text = content.strip().rstrip(".!?")
    if key == "allergies":
        return "None reported" if _yes_no(text) is False else text
    if key in ("child_name", "parent_name"):
        text = _NAME_PREFIXES.sub("", text).strip()
        return text.title() if text.islower() else text
    if key == "parent_email":
        # Spoken emails often come through as "jane at gmail dot com".
        text = re.sub(r"\s+at\s+", "@", text, flags=re.IGNORECASE)
        text = re.sub(r"\s+dot\s+", ".", text, flags=re.IGNORECASE)
        return text.replace(" ", "").lower()
    if key == "tshirt_size":
        return text.upper() if len(text) <= 3 else (text.title() if text.islower() else text)
    return text


def _details_complete(state: CampState) -> bool:
    return all(state.get(k) for k, _q, _m in DETAIL_FIELDS)


def _route(state: CampState) -> str:
    if state.get("completed"):
        return "closing"
    if not state.get("gender") or state.get("age") is None:
        return "intake"
    if state.get("asked_anything_else"):
        return "anything_else_reask"   # asked but unclear (yes/no already handled)
    if not state.get("selected_camp"):
        return "offer"
    if not state.get("camp_presented"):
        return "present"
    if state.get("interest") is None:
        return "interest_reask"
    if not state.get("sessions_presented"):
        return "sessions"
    if not state.get("tuition_stated"):
        return "tuition"
    if state.get("register_answer") is None:
        return "register_reask"
    if state.get("register_answer") is False:
        return "decline"
    if not _details_complete(state):
        return "details"
    return "email"


def _closing_node(state: CampState) -> CampState:
    state["reply"] = "Thanks for calling Running Brook Camps. Have a great day!"
    return state


def build_graph():
    g = StateGraph(CampState)
    nodes = {
        "intake": intake_node, "offer": offer_camps_node, "present": present_camp_node,
        "interest_reask": interest_reask_node, "sessions": sessions_node,
        "tuition": tuition_node, "register_reask": register_reask_node,
        "details": details_node, "email": email_node, "decline": decline_node,
        "anything_else_reask": anything_else_reask_node, "closing": _closing_node,
    }
    for name, fn in nodes.items():
        g.add_node(name, fn)

    g.set_conditional_entry_point(_route, {name: name for name in nodes})
    for name in nodes:
        g.add_edge(name, END)
    return g.compile()


GRAPH = build_graph()


def process_turn(messages: list[dict]) -> tuple[str, bool]:
    """Return (reply, end_call) for one parent turn. end_call is True once the
    conversation has reached its terminal goodbye, so the caller can hang up."""
    state = hydrate(messages)
    result = GRAPH.invoke(state)
    reply = result.get("reply") or "Sorry, I didn't catch that. Could you say it again?"
    end_call = bool(result.get("completed"))
    print(
        f"[turn] user={state.get('last_user')!r} camp={state.get('selected_camp')} "
        f"presented={state.get('camp_presented')} interest={state.get('interest')} "
        f"session={state.get('selected_session')} reg={state.get('register_answer')} "
        f"registered={state.get('registered')} end_call={end_call} -> {reply[:60]!r}",
        file=sys.stderr,
    )
    return reply, end_call


def run_turn(messages: list[dict]) -> str:
    """Reply-only helper (used by tests)."""
    return process_turn(messages)[0]
