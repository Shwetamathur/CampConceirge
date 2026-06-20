"""Camp Advisor agent — the required Nebius Token Factory model call.

Given the child's grade and the eligible-program fact sheet, Nebius generates a
warm, spoken recommendation that names the camps, states tuition, confirms that
registration is open, and asks whether the parent wants to register now.
"""
from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agents.state import CampState
from app.config import settings
from app.data import camps

_SYSTEM = (
    "You are a warm voice concierge for Running Brook Camps, speaking out loud, so "
    "use natural spoken sentences — no markdown, bullets, or headings. Using ONLY "
    "the facts provided, do all of the following: "
    "(1) name the programs this child is eligible for based on their grade; "
    "(2) for those programs, read out the available two-week sessions with their "
    "dates and tuition; "
    "(3) mention the $50 registration fee and $300 per-session deposit, and note "
    "that multi-session and sibling discounts exist; "
    "(4) confirm registration is open for summer 2026; and "
    "(5) end by asking exactly: 'Would you like to register now?'. "
    "Keep it conversational and reasonably brief. Do not invent programs, prices, "
    "or dates — if something isn't in the facts, don't say it."
)


def _nebius_llm() -> ChatOpenAI:
    return ChatOpenAI(
        base_url=settings.nebius_base_url,
        api_key=settings.nebius_api_key,
        model=settings.nebius_model,
        temperature=0.4,
        timeout=30,
    )


def advisor_node(state: CampState) -> CampState:
    """Produce the spoken camp recommendation via Nebius."""
    grade = int(state.get("grade", 0))
    eligible = camps.eligible_programs(grade)
    state["eligible_camps"] = [sp.name for sp in eligible]

    facts = camps.facts_block(grade)
    child = state.get("gender", "child")
    pronoun = "him" if child == "son" else "her"

    try:
        llm = _nebius_llm()
        resp = llm.invoke(
            [
                SystemMessage(content=_SYSTEM),
                HumanMessage(
                    content=(
                        f"The parent is registering their {child}. "
                        f"Recommend camps for {pronoun}.\n\nFACTS:\n{facts}"
                    )
                ),
            ]
        )
        reply = resp.content.strip()
    except Exception:
        # Deterministic fallback so the voice flow never dead-ends if Nebius is down.
        names = ", ".join(sp.name for sp in eligible) or "our Day Camp"
        reply = (
            f"For {pronoun}, the options are {names}. There are four two-week "
            f"sessions from {camps.SEASON}, with tuition plus a "
            f"${camps.REGISTRATION_FEE} registration fee and a ${camps.SESSION_DEPOSIT} "
            "deposit per session. Registration is open now. "
            "Would you like to register now?"
        )

    state["reply"] = reply
    state["recommendation_given"] = True
    return state
