"""Registration email tool — sends a summary to the camp office via Resend."""
from __future__ import annotations

from typing import Any

import resend

from app.config import settings
from app.data import camps


def _format_body(summary: dict[str, Any]) -> str:
    child_name = summary.get("child_name") or "(not given)"
    gender = summary.get("gender", "unknown")
    age = summary.get("age", "unknown")
    grade = summary.get("grade", "unknown")
    parent_name = summary.get("parent_name") or "(not given)"
    parent_phone = summary.get("parent_phone") or "(not given)"
    parent_email = summary.get("parent_email") or "(not given)"
    emergency = summary.get("emergency_contact") or "(not given)"
    allergies = summary.get("allergies") or "(none reported)"
    tshirt = summary.get("tshirt_size") or "(not given)"
    pickup = summary.get("pickup_dropoff") or "(not given)"
    selected = summary.get("selected_camp") or "(not specified — parent to confirm)"
    session = summary.get("selected_session") or "(not specified)"
    tuition = summary.get("tuition") or "(see camp office)"

    return (
        "A parent requested camp registration through the voice concierge.\n\n"
        f"Camper name: {child_name}\n"
        f"Child: {gender}\n"
        f"Age: {age}  (approx. completed grade {grade})\n"
        f"T-shirt size: {tshirt}\n"
        f"Allergies / medical: {allergies}\n\n"
        f"Parent / guardian: {parent_name}\n"
        f"Contact phone: {parent_phone}\n"
        f"Email: {parent_email}\n"
        f"Emergency contact: {emergency}\n"
        f"Pickup / dropoff: {pickup}\n\n"
        f"Selected program: {selected}\n"
        f"Selected session: {session}\n"
        f"Tuition for that session: {tuition}\n"
        f"Plus: ${camps.REGISTRATION_FEE} registration fee and "
        f"${camps.SESSION_DEPOSIT} deposit per session.\n\n"
        "Action: please follow up to complete forms, photo upload, and payment "
        "at https://www.runningbrook.org/how-to-register"
    )


def send_registration_email(summary: dict[str, Any]) -> dict[str, Any]:
    """Send the registration-request email. Returns the Resend API response."""
    if not settings.resend_api_key:
        raise RuntimeError("RESEND_API_KEY is not configured")

    resend.api_key = settings.resend_api_key
    name = summary.get("child_name") or summary.get("gender", "child")
    camp = summary.get("selected_camp") or "camp"
    params: resend.Emails.SendParams = {
        "from": settings.email_from,
        "to": [settings.registration_email_to],
        "subject": f"New registration — {name} for {camp}",
        "text": _format_body(summary),
    }
    return resend.Emails.send(params)
