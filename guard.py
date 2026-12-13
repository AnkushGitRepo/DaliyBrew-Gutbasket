"""Output check: every number in an answer must match a number AND unit in the context that was sent.

No allowlist of small numbers. Ranges (2–6°C) cover both ends only. Numbers the customer typed are exempt.
Limit: only digits and the number words in WORDS are read; other spelled-out numbers are not checked.
"""
import re
from dataclasses import dataclass

UNIT_MAP = {
    "day": "day", "days": "day", "din": "day",
    "hour": "hour", "hours": "hour", "hr": "hour", "hrs": "hour", "ghante": "hour", "ghanta": "hour", "ghanto": "hour",
    "week": "week", "weeks": "week", "hafte": "week", "hafta": "week",
    "month": "month", "months": "month", "mahine": "month", "mahina": "month",
    "minute": "minute", "minutes": "minute", "min": "minute", "mins": "minute",
    "mg": "mg", "ml": "ml", "g": "g", "gm": "g", "gram": "g", "grams": "g", "kg": "kg",
    "%": "%", "percent": "%", "°c": "°c", "c": "°c",
    "rs": "rupee", "rupee": "rupee", "rupees": "rupee", "inr": "rupee", "₹": "rupee",
    "part": "part", "parts": "part", "pack": "pack", "packs": "pack",
    "bottle": "bottle", "bottles": "bottle", "cup": "cup", "cups": "cup", "jar": "jar", "jars": "jar",
    "teaspoon": "teaspoon", "teaspoons": "teaspoon", "tsp": "teaspoon", "am": "am", "pm": "pm",
}
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "twelve": 12, "fourteen": 14, "sixteen": 16, "thirty": 30, "sixty": 60}
_UNIT_WORDS = "|".join(sorted((re.escape(u) for u in UNIT_MAP if u.isalpha()), key=len, reverse=True))
_WORD_NUM = re.compile(rf"\b({'|'.join(WORDS)})\b(?=[\s-]+(?:business\s+)?(?:{_UNIT_WORDS})\b)", re.I)
_NUMBER = re.compile(
    r"(?<![A-Za-z0-9.])(₹|rs\.?\s*)?(\d+(?:\.\d+)?)(?:\s*[–-]\s*(\d+(?:\.\d+)?))?(%|\s*°\s*c\b)?",
    re.I,
)
_FOLLOWING_WORDS = re.compile(r"(?:[ \t-]+[A-Za-z]+){1,2}")


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    ungrounded: tuple


def _normalise(text: str) -> str:
    text = text.replace(",", "") if re.search(r"\d,\d{3}", text) else text
    return _WORD_NUM.sub(lambda m: str(WORDS[m.group(1).lower()]), text)


def _unit_after(text: str, end: int, attached: str) -> str:
    if attached:
        return UNIT_MAP.get(attached.replace(" ", "").lower(), "")
    match = _FOLLOWING_WORDS.match(text, end)
    if not match:
        return ""
    for word in re.findall(r"[A-Za-z]+", match.group(0)):
        if word.lower() in UNIT_MAP:
            return UNIT_MAP[word.lower()]
    return ""


def quantities(text: str) -> list:
    """List of (value, unit) pairs. A range yields both ends. The unit is the first unit word within two words after
    the number; with none, the unit is ''."""
    text = _normalise(text)
    found = []
    for m in _NUMBER.finditer(text):
        prefix, first, second, attached = m.groups()
        unit = "rupee" if prefix else _unit_after(text, m.end(), attached or "")
        for raw in (first, second):
            if raw is not None:
                found.append((float(raw), unit))
    return found


def check_answer(answer: str, context: str, user_text: str = "") -> GuardResult:
    ctx = quantities(context)
    ctx_pairs = set(ctx)
    ctx_values = {v for v, _ in ctx}
    typed = quantities(user_text)
    typed_pairs = set(typed)
    typed_values = {v for v, u in typed if u == ""}
    bad = []
    for value, unit in quantities(answer):
        grounded = (value, unit) in ctx_pairs or (unit == "" and value in ctx_values)
        exempt = (value, unit) in typed_pairs or (unit == "" and value in typed_values)
        if not grounded and not exempt:
            bad.append((value, unit))
    return GuardResult(not bad, tuple(bad))
