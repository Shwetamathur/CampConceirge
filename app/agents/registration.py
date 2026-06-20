"""Finalization nodes — send the registration email, or decline; then ask if the
parent wants to register for anything else."""
from __future__ import annotations

from app.agents.flow import Q_ANYTHING_ELSE, selected_sp
from app.agents.state import CampState
from app.data import camps
from app.tools import email_tool


def email_node(state: CampState) -> CampState:
    """Send the registration email for the chosen camp, then ask 'anything else?'."""
    _, sp = selected_sp(state)
    label = state.get("selected_session")
    price = camps.tuition_for(sp, label) if (sp and label) else None
    child = state.get("child_name") or "the camper"

    summary = {
        "child_name": state.get("child_name"),
        "gender": state.get("gender"),
        "age": state.get("age"),
        "grade": state.get("grade"),
        "parent_name": state.get("parent_name"),
        "parent_phone": state.get("parent_phone"),
        "parent_email": state.get("parent_email"),
        "emergency_contact": state.get("emergency_contact"),
        "allergies": state.get("allergies"),
        "tshirt_size": state.get("tshirt_size"),
        "pickup_dropoff": state.get("pickup_dropoff"),
        "selected_camp": state.get("selected_camp"),
        "selected_session": (
            f"{label} ({camps.SESSIONS.get(label, '')})" if label else None
        ),
        "tuition": f"${price:,}" if price is not None else None,
    }
    try:
        email_tool.send_registration_email(summary)
        state["email_sent"] = True
        # "send the registration email" is the marker hydrate uses to record the camp.
        state["reply"] = (
            f"Perfect — I'll send the registration email to our office now for "
            f"{child}'s spot in {state.get('selected_camp')}. {Q_ANYTHING_ELSE}"
        )
    except Exception:
        state["reply"] = (
            "I tried to submit your registration but hit a problem sending the email. "
            f"Please call the camp office at 781-314-0994. {Q_ANYTHING_ELSE}"
        )
    state["asked_anything_else"] = True
    return state


def decline_node(state: CampState) -> CampState:
    """Parent said no to registering this camp — offer to do something else."""
    state["reply"] = f"No problem, I won't register that one. {Q_ANYTHING_ELSE}"
    state["asked_anything_else"] = True
    return state
