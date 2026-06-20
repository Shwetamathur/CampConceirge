"""Running Brook Camps — Summer 2026 data.

Sourced from the official camp guide (Running_Brook_Camps_Summer_2026_Guide.md).
The guide groups campers by *grade completed*; the voice flow asks the parent for
the child's *age*, so ``age_to_grade`` estimates the completed grade before
``eligible_programs`` filters the offerings.
"""
from __future__ import annotations

from dataclasses import dataclass

# --- Camp basics -----------------------------------------------------------
LOCATION = "785 Beaver Street, Waltham, MA (Chapel Hill–Chauncy Hall campus)"
PHONE = "781-314-0994"
ABOUT = (
    "Running Brook Camps has run for over 25 years in Waltham, Massachusetts. "
    "It's an ACA-accredited, non-competitive day camp for kids from age three and "
    "a half through high school, focused on safety, fun, and trying new things."
)

# --- Sessions --------------------------------------------------------------
SESSIONS: dict[str, str] = {
    "Session 1": "June 22 to July 2",
    "Session 2": "July 6 to July 17",
    "Session 3": "July 20 to July 31",
    "Session 4": "August 3 to August 14",
    "WOW Week": "August 17 to August 21",
}
SEASON = "June 22 through August 14, 2026, in four two-week sessions"

# --- Fees & status ---------------------------------------------------------
REGISTRATION_FEE = 50          # per child per calendar year, USD
SESSION_DEPOSIT = 300          # per two-week session, USD
CREDIT_CARD_FEE_PCT = 3        # convenience fee for credit-card payments
PAYMENT_DUE = "March 31, 2026"
REGISTRATION_STATUS = (
    "Registration is open now for summer 2026. A $50 registration fee and a $300 "
    "deposit per session are due at sign-up, with full payment due March 31, 2026."
)
DISCOUNTS = (
    "Discounts: multi-session savings (5–10% off for Day Camp; $100 off three or "
    "more Adventures or Creative Arts sessions), a 5% sibling discount, and a 10% "
    "Waltham resident discount."
)


@dataclass(frozen=True)
class SubProgram:
    name: str
    grade_min: int                 # completed-grade range (0 = preschool/K)
    grade_max: int
    blurb: str
    sessions: dict[str, int]       # session label -> tuition (USD)


@dataclass(frozen=True)
class Program:
    name: str
    blurb: str
    subprograms: list[SubProgram]


_S1234 = ("Session 1", "Session 2", "Session 3", "Session 4")


def _tuition(*amounts: int) -> dict[str, int]:
    return dict(zip(_S1234, amounts))


PROGRAMS: list[Program] = [
    Program(
        "Day Camp",
        "The flagship program: a wide variety of activities on campus including "
        "swimming, arts, games, and (grade 2+) archery, a challenge course, and STEAM.",
        [
            SubProgram(
                "Day Camp", 0, 6,
                "Co-ed groups by grade, ages 3.5 through completed 6th grade. "
                "Also offers WOW Week (Aug 17–21, $900) for completed K–5th.",
                _tuition(1615, 1795, 1795, 1750),
            ),
        ],
    ),
    Program(
        "Adventures",
        "Day trips and overnight camping around New England for completed grades 4–8.",
        [
            SubProgram("Adventures: Excursions", 4, 5,
                       "Intro adventures for younger campers — day trips and on-campus activities.",
                       _tuition(1935, 2150, 2150, 2095)),
            SubProgram("Adventures: Trekkers", 5, 6,
                       "A step up in adventure level for completed 5th–6th graders.",
                       _tuition(1868, 2075, 2075, 2020)),
            SubProgram("Adventures: Voyagers", 7, 8,
                       "The most advanced adventures program, with longer, tougher trips.",
                       _tuition(1890, 2100, 2100, 2045)),
            SubProgram("Adventures: Arts Away", 6, 8,
                       "A hybrid of adventures and arts, offered Session 2 only.",
                       {"Session 2": 2080}),
        ],
    ),
    Program(
        "Creative Arts",
        "Performing, visual, and creative arts workshops in the campus arts center.",
        [
            SubProgram("Creative Arts: Art Apprentices", 3, 5,
                       "Intro to a wide variety of visual and performing arts.",
                       _tuition(1660, 1845, 1845, 1800)),
            SubProgram("Creative Arts: Inspiring Innovators", 6, 8,
                       "A deeper dive with studio time and classes by local artists.",
                       _tuition(1660, 1845, 1845, 1800)),
        ],
    ),
    Program(
        "Leadership Training Program",
        "A structured leadership program for teens who enjoy working with younger "
        "children; four consecutive weeks required.",
        [
            SubProgram("Leadership Training (1st Year)", 7, 9,
                       "First-year LTP. Tuition $2,560 (Sessions 1 & 2) or $2,660 (Sessions 3 & 4).",
                       {"Sessions 1 & 2": 2560, "Sessions 3 & 4": 2660}),
            SubProgram("Leadership Training (2nd Year)", 7, 9,
                       "Second-year LTP (by recommendation). Tuition $1,705 or $1,780.",
                       {"Sessions 1 & 2": 1705, "Sessions 3 & 4": 1780}),
        ],
    ),
]


def age_to_grade(age: int) -> int:
    """Estimate the grade just *completed* for a given summer age (age - 6, floored)."""
    return max(0, age - 6)


def eligible_programs(grade: int) -> list[SubProgram]:
    """All sub-programs whose completed-grade range includes ``grade``."""
    out: list[SubProgram] = []
    for program in PROGRAMS:
        for sp in program.subprograms:
            if sp.grade_min <= grade <= sp.grade_max:
                out.append(sp)
    return out


def _sessions_phrase(sp: SubProgram) -> str:
    parts = []
    for label, price in sp.sessions.items():
        dates = SESSIONS.get(label, "")
        parts.append(f"{label} ({dates}) ${price:,}" if dates else f"{label} ${price:,}")
    return "; ".join(parts)


def primary_program(grade: int) -> tuple["Program | None", "SubProgram | None"]:
    """The single best-fit (program, sub-program) for a grade — first eligible match."""
    for program in PROGRAMS:
        for sp in program.subprograms:
            if sp.grade_min <= grade <= sp.grade_max:
                return program, sp
    return None, None


def eligible_program_choices(grade: int) -> list[tuple["Program", "SubProgram"]]:
    """One (program, sub-program) per top-level Program that has an eligible option."""
    out: list[tuple[Program, SubProgram]] = []
    for program in PROGRAMS:
        elig = [sp for sp in program.subprograms if sp.grade_min <= grade <= sp.grade_max]
        if elig:
            out.append((program, elig[0]))
    return out


def subprogram_by_name(name: str) -> tuple["Program | None", "SubProgram | None"]:
    for program in PROGRAMS:
        for sp in program.subprograms:
            if sp.name == name:
                return program, sp
    return None, None


# Keywords used to map a spoken program choice to its eligible sub-program.
# Adventures is checked before Creative Arts so "arts away" resolves correctly.
_PROGRAM_KEYWORDS = {
    "Day Camp": ["day camp", "day"],
    "Adventures": ["adventure", "trekker", "voyager", "excursion", "arts away", "camping", "trip"],
    "Creative Arts": ["creative", "art", "inspiring", "performing", "visual", "drama", "ceramic", "music"],
    "Leadership Training Program": ["leadership", "ltp", "leader"],
}


def match_program_choice(grade: int, text: str) -> "SubProgram | None":
    """Pick the eligible sub-program whose program the parent named."""
    t = text.lower()
    for program, sp in eligible_program_choices(grade):
        for kw in _PROGRAM_KEYWORDS.get(program.name, []):
            if kw in t:
                return sp
    return None


def two_sentence_summary(program: "Program", sp: "SubProgram") -> str:
    """Generic fallback description (program + sub-program blurbs)."""
    return f"{sp.blurb} {program.blurb}"


# Hand-written, fixed 2-sentence summaries spoken when presenting each camp.
# Static so the present step never has to call the LLM (no pause on the call).
SUMMARIES: dict[str, str] = {
    "Day Camp":
        "Day Camp is our flagship on-campus program, with swimming, arts and "
        "crafts, music, drama, and games every day. Campers in second grade and up "
        "also enjoy archery, a challenge course, and hands-on STEAM activities.",
    "Adventures: Excursions":
        "Excursions is a gentle introduction to our Adventures program for younger "
        "campers, mixing day trips with on-campus activities. It's a first taste of "
        "exploring New England with new friends.",
    "Adventures: Trekkers":
        "Trekkers steps up the adventure for fifth and sixth graders, with day trips "
        "and overnight camping around New England. Campers build outdoor skills and "
        "confidence on longer excursions.",
    "Adventures: Voyagers":
        "Voyagers is our most advanced Adventures program, featuring longer, more "
        "challenging overnight expeditions across the Northeast. It's built for "
        "older campers ready for real outdoor adventure.",
    "Adventures: Arts Away":
        "Arts Away is a unique hybrid that blends adventure trips with hands-on arts, "
        "offered during Session 2 only. Campers explore New England while creating "
        "art along the way.",
    "Creative Arts: Art Apprentices":
        "Art Apprentices introduces younger campers to a wide variety of visual and "
        "performing arts. They rotate through workshops like ceramics, music, drama, "
        "and visual arts in our campus arts center.",
    "Creative Arts: Inspiring Innovators":
        "Inspiring Innovators is a deeper dive into the arts for older campers, with "
        "studio time and classes led by local artists. They explore performance, "
        "visual, and creative arts in our campus arts center.",
    "Leadership Training (1st Year)":
        "The Leadership Training Program is a structured experience for teens who "
        "love working with younger children. First-year participants split each day "
        "between leadership training and helping lead a camp group.",
    "Leadership Training (2nd Year)":
        "Second-year Leadership Training builds on the first summer for teens invited "
        "to return. Participants take on more responsibility mentoring campers and "
        "developing advanced leadership skills.",
}


def summary_for(sp: "SubProgram") -> str:
    """The fixed 2-sentence summary for a camp (no LLM call)."""
    return SUMMARIES.get(sp.name) or sp.blurb


def session_labels(sp: "SubProgram") -> list[str]:
    """Human-readable 'Session 1 (June 22 – July 2)' strings for a sub-program."""
    out = []
    for label in sp.sessions:
        dates = SESSIONS.get(label, "")
        out.append(f"{label} ({dates})" if dates else label)
    return out


def tuition_for(sp: "SubProgram", label: str) -> int | None:
    return sp.sessions.get(label)


def match_session(sp: "SubProgram", text: str) -> str | None:
    """Map a spoken answer ('session two', 'the first one', 'July') to a session label.

    Handles digits ("session 2"), spoken cardinals ("session two"), and ordinals
    ("the second one"), since speech-to-text usually writes numbers as words.
    """
    import re

    t = text.lower()
    ordinals = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
    cardinals = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}

    def _found(mapping: dict[str, int]) -> set[int]:
        return {v for w, v in mapping.items() if re.search(rf"\b{w}\b", t)}

    # Tiered so "the second one" reads as 2 (ordinal), not 1 (the pronoun "one").
    nums = {int(n) for n in re.findall(r"\d+", t) if 0 < int(n) < 10}
    if not nums:
        nums = _found(ordinals)
    if not nums:
        nums = _found(cardinals)

    for label in sp.sessions:
        label_nums = {int(n) for n in re.findall(r"\d+", label)}
        if nums & label_nums:
            return label
    # Month fallbacks.
    if "june" in t and "Session 1" in sp.sessions:
        return "Session 1"
    if "august" in t:
        for label in ("Session 4", "WOW Week", "Sessions 3 & 4"):
            if label in sp.sessions:
                return label
    if "july" in t and "Session 2" in sp.sessions:
        return "Session 2"
    return None


def facts_block(grade: int) -> str:
    """Detailed fact sheet handed to the Advisor model so it speaks accurate info."""
    eligible = eligible_programs(grade)
    lines = [
        f"About: {ABOUT}",
        f"Child's approximate completed grade: {grade}",
        "Eligible programs and their sessions:",
    ]
    for sp in eligible:
        lines.append(f"  - {sp.name} (completed grades {sp.grade_min}-{sp.grade_max}): "
                     f"{sp.blurb} Sessions: {_sessions_phrase(sp)}.")
    lines.append(
        f"Fees: ${REGISTRATION_FEE} registration per child plus a ${SESSION_DEPOSIT} "
        f"deposit per two-week session. {SEASON}."
    )
    lines.append(DISCOUNTS)
    lines.append(REGISTRATION_STATUS)
    return "\n".join(lines)
