"""Output checks on a generated answer.

1. `check_answer`: every number in the answer must match a number AND unit in the context that was sent.
   No allowlist of small numbers. Ranges (2–6°C) cover both ends only. Numbers the customer typed are exempt.
2. `promise_hits`: the answer must not promise a refund, replacement, credit, cancellation, delivery or order status,
   and must not say a product is (un)safe for a health condition.

Known limits, stated plainly:
- Numbers are matched as (value, unit) pairs, not as facts: "7 days" passes if the context says 7 days about anything.
- Only digits and the number words in WORDS are read; "a week", "tomorrow" or "fifteen days" are not numbers here.
- The promise check is a list of phrases, a safety net and not a proof; the prompt and fixed replies do the main work.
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
    "%": "%", "percent": "%", "°c": "°c", "°f": "°f", "c": "°c",
    "rs": "rupee", "rupee": "rupee", "rupees": "rupee", "inr": "rupee", "₹": "rupee",
    "usd": "foreign", "dollar": "foreign", "dollars": "foreign", "eur": "foreign", "euro": "foreign", "euros": "foreign",
    "pound": "foreign", "pounds": "foreign", "aed": "foreign", "dirham": "foreign", "dirhams": "foreign",
    "part": "part", "parts": "part", "pack": "pack", "packs": "pack",
    "bottle": "bottle", "bottles": "bottle", "cup": "cup", "cups": "cup", "jar": "jar", "jars": "jar",
    "teaspoon": "teaspoon", "teaspoons": "teaspoon", "tsp": "teaspoon", "am": "am", "pm": "pm",
}
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "twelve": 12, "fourteen": 14, "sixteen": 16, "thirty": 30, "sixty": 60}
_UNIT_WORDS = "|".join(sorted((re.escape(u) for u in UNIT_MAP if u.isalpha()), key=len, reverse=True))
_WORD_NUM = re.compile(rf"\b({'|'.join(WORDS)})\b(?=[\s-]+(?:business\s+)?(?:{_UNIT_WORDS})\b)", re.I)
_DASH = "[–—‑-]"
_NUMBER = re.compile(
    rf"(?<![A-Za-z0-9.])(₹|rs\.?\s*|\$|£|€)?(\d+(?:\.\d+)?)(?:\s*{_DASH}\s*(\d+(?:\.\d+)?))?(\s*%|\s*°\s*[cf]\b)?",
    re.I,
)
_FOLLOWING_WORDS = re.compile(r"(?:[ \t-]*[A-Za-z]+){1,2}")
_TIME_OF_DAY = re.compile(r"\b(\d{1,2}):\d{2}\b")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}\b)")
_EQUIVALENT_UNITS = {"pack": "bottle"}  # a 6-pack of 200 ml bottles is 6 bottles

PROMISE_PATTERNS = [
    r"\b(we|i)(\s+will|'ll|\s+can|\s+shall|\s+are going to)\s+(refund|replace|re-?send|resend|send you|ship|dispatch|credit|cancel|issue|reimburse|compensate|arrange)",
    r"\b(refund|replacement|credit|reimbursement|compensation)\b[^.!?\n]{0,25}\b(will be|has been|is being|have been|is on its way|will ship)",
    r"\b(has|have|had) been (cancel+ed|refunded|packed|shipped|dispatched|delivered|processed)",
    r"\b(order|parcel|package) (is|was|has been|will be) (cancel+ed|packed|shipped|dispatched|out for delivery|delivered)",
    r"\b(will|should|going to) (arrive|reach|be delivered|be with you)\b",
    r"\b(by|on|before) (tomorrow|today|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    r"\bfree (bottle|pack|coffee|shipping on this)\b|\bon us\b",
    r"\b(refund|replacement|bhej)\s+(kar\s+)?(de(nge|ngi)|dunga|dungi)\b|\bho jayega\b|\bcancel (kar )?(diya|kar diya)\b",
]
MEDICAL_VERDICT_PATTERNS = [
    r"\b(is|are|it's|it is|they're|totally|completely|perfectly|generally|should be) (safe|fine|okay|ok|harmless|alright)\b",
    r"\b(not|isn't|aren't|un)\s*safe\b|\bsafe (for|to|during|when)\b",
    r"\byou (can|may|should|shouldn't|should not|must not|can't|cannot) (safely )?(drink|have|take|avoid|skip|stop|limit|cut)\b",
    r"\bno (problem|harm|issue)\b|\bbilkul (safe|theek)\b|\bsafe hai\b",
]


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    ungrounded: tuple


def _normalise(text: str) -> str:
    text = _TIME_OF_DAY.sub(lambda m: m.group(1), text)
    text = _THOUSANDS.sub("", text)
    return _WORD_NUM.sub(lambda m: str(WORDS[m.group(1).lower()]), text)


def _unit_after(text: str, end: int, attached: str) -> str:
    if attached:
        return UNIT_MAP.get(re.sub(r"\s+", "", attached).lower(), "")
    match = _FOLLOWING_WORDS.match(text, end)
    if not match:
        return ""
    for word in re.findall(r"[A-Za-z]+", match.group(0)):
        if word.lower() in UNIT_MAP:
            return UNIT_MAP[word.lower()]
    return ""


def _prefix_unit(prefix: str) -> str:
    return "rupee" if prefix.lower().startswith(("₹", "rs")) else "foreign"


def quantities(text: str) -> list:
    """List of (value, unit) pairs. A range yields both ends. The unit is attached (250g, 60%), or the first unit word
    within two words after the number; with none, the unit is ''."""
    text = _normalise(text)
    found = []
    for m in _NUMBER.finditer(text):
        prefix, first, second, attached = m.groups()
        unit = _prefix_unit(prefix) if prefix else _unit_after(text, m.end(), attached or "")
        for raw in (first, second):
            if raw is not None:
                found.append((float(raw), unit))
    return found


def check_answer(answer: str, context: str, user_text: str = "") -> GuardResult:
    ctx = quantities(context)
    ctx_pairs = set(ctx) | {(v, _EQUIVALENT_UNITS[u]) for v, u in ctx if u in _EQUIVALENT_UNITS}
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


def promise_hits(answer: str, health_context: bool = False) -> list:
    """Phrases that promise an action, a date or an order status, or give a health verdict (when `health_context`)."""
    patterns = PROMISE_PATTERNS + (MEDICAL_VERDICT_PATTERNS if health_context else [])
    return [p for p in patterns if re.search(p, answer, re.I)]
