"""End-to-end tests for the multi-camp, multi-registration guided flow (offline).

The Nebius camp-summary call and the Resend email tool are stubbed.
"""
from __future__ import annotations

import app.agents.flow as flow
import app.tools.email_tool as email_tool
from app.graph import run_turn


class _FakeResp:
    def __init__(self, content: str):
        self.content = content


class _FakeLLM:
    def invoke(self, _messages):
        return _FakeResp("It's a wonderful program. Campers love it.")


def _patch(monkeypatch):
    monkeypatch.setattr(flow, "_nebius_llm", lambda: _FakeLLM())
    calls = []
    monkeypatch.setattr(
        email_tool, "send_registration_email",
        lambda s: calls.append(s) or {"id": "test"},
    )
    return calls


class Convo:
    """Drives run_turn, accumulating the real assistant replies as history."""
    def __init__(self):
        self.hist: list[dict] = []

    def say(self, text: str) -> str:
        self.hist.append({"role": "user", "content": text})
        reply = run_turn(self.hist)
        self.hist.append({"role": "assistant", "content": reply})
        return reply


def test_offer_then_not_interested_reoffers(monkeypatch):
    _patch(monkeypatch)
    c = Convo()

    r1 = c.say("register my 12 year old son")
    assert "which of these would you like to hear about" in r1.lower()
    for camp in ("Day Camp", "Adventures", "Creative Arts"):
        assert camp in r1

    r2 = c.say("Creative Arts")
    assert "are you interested in this camp" in r2.lower()

    # "No" must re-offer the OTHER camps, not jump to this camp's sessions.
    r3 = c.say("no I'm not interested in that one")
    assert "which session" not in r3.lower()
    assert "Creative Arts" not in r3          # declined camp dropped
    assert "Day Camp" in r3 and "Adventures" in r3


def test_full_registration_collects_details_and_emails(monkeypatch):
    calls = _patch(monkeypatch)
    c = Convo()

    c.say("register my 12 year old son")
    c.say("Creative Arts")
    assert "are you interested" in c.hist[-1]["content"].lower()
    r = c.say("yes")
    assert "which session" in r.lower()
    r = c.say("session 2")
    assert "$1,845" in r and "go ahead and register" in r.lower()
    r = c.say("yes")
    assert "first name" in r.lower()
    r = c.say("his name is jake")
    assert "your name" in r.lower()
    r = c.say("Sarah Lee")
    assert "phone number" in r.lower()
    r = c.say("555 123 4567")
    assert "email" in r.lower()
    r = c.say("sarah at gmail dot com")
    assert "emergency contact" in r.lower()
    r = c.say("John Lee 555 987 6543")
    assert "allergies" in r.lower()
    r = c.say("no allergies")
    assert "t-shirt size" in r.lower()
    r = c.say("youth medium")
    assert "get to and from camp" in r.lower()
    r = c.say("parent pickup")
    # Email sent exactly once, with all collected details.
    assert len(calls) == 1
    s = calls[0]
    assert s["child_name"] == "Jake"
    assert s["parent_name"] == "Sarah Lee"
    assert s["parent_phone"] == "555 123 4567"
    assert s["parent_email"] == "sarah@gmail.com"
    assert s["emergency_contact"] == "John Lee 555 987 6543"
    assert s["allergies"] == "None reported"
    assert s["tshirt_size"] == "Youth Medium"
    assert s["pickup_dropoff"] == "parent pickup"
    assert s["selected_camp"] == "Creative Arts: Inspiring Innovators"
    assert "Session 2" in s["selected_session"]
    assert s["tuition"] == "$1,845"
    assert "anything else" in r.lower()


def test_second_registration_reuses_details(monkeypatch):
    calls = _patch(monkeypatch)
    c = Convo()
    for turn in ("register my 12 year old son", "Creative Arts", "yes", "session 2",
                 "yes", "Jake", "Sarah", "555 1234", "sarah at gmail dot com",
                 "John 555 9999", "none", "medium", "parent pickup"):
        c.say(turn)
    assert len(calls) == 1

    # "Yes, register for another" -> offer remaining (Creative Arts excluded).
    r = c.say("yes I want to register for another camp")
    assert "Creative Arts" not in r
    assert "Day Camp" in r

    # Register Day Camp -> no detail questions again, straight to a second email.
    c.say("Day Camp")
    c.say("yes")
    r = c.say("session 1")
    assert "go ahead and register" in r.lower()
    r = c.say("yes")
    assert len(calls) == 2
    assert calls[1]["selected_camp"] == "Day Camp"
    assert calls[1]["child_name"] == "Jake"     # reused, not re-asked


def test_single_eligible_skips_menu(monkeypatch):
    _patch(monkeypatch)
    c = Convo()
    # Age 15 -> grade 9 -> only Leadership Training; no menu.
    r1 = c.say("register my 15 year old")
    assert "son or your daughter" in r1.lower()
    r2 = c.say("my daughter")
    assert "Leadership Training (1st Year)" in r2
    assert "are you interested in this camp" in r2.lower()
