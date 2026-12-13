"""Routing policy in plain, testable code. Rules run first; the decision model adds signals; `route` is a pure function."""
import re
from dataclasses import dataclass, field
from typing import Optional

SAFETY_RE = re.compile(
    # pregnancy, nursing, children
    r"pregnan|\bexpecting\b|months? along|trimester|breast\s*-?\s*feed|\blactat|\bnursing\b|\bgarbh|doodh pilane|conceiv|"
    r"\b(kid|kids|child|children|baby|babies|infant|toddler|teen(ager)?|son|daughter|bachch\w*|bachon|bacche)\b|\d+\s*-?\s*(year|yr)s?\s*-?\s*old|\belderly\b|"
    # heart, blood pressure, sugar and other conditions
    r"\bheart\b|\bcardiac\b|palpitat|chest pain|\bdil (ki|ka)\b|\bbp\b|blood\s*(pressure|sugar|thinner)|hypertension|cholesterol|\bstroke\b|"
    r"diabet|\bshugar|\bsugar (ki|ka|level|patient)|\bthyroid|\basthma|\bepilep|\bseizure|\bulcer|\bgerd\b|\breflux|heartburn|\bibs\b|\bpcos\b|"
    r"migraine|anemi|anaemi|cancer|\bkidney|\bliver\b|surger|\boperation\b|bimari|depress|\banxiety\b|\binsomnia\b|\badhd\b|dizz|symptom|\bcondition\b|"
    # medicines
    r"medicine|medication|\bmeds\b|tablet|\bpills?\b|dawai|dawa\b|antibiotic|antidepress|warfarin|metformin|lithium|\bsteroid|insulin|prescri|"
    r"\bi\s*(take|am taking|'m taking|am on|'m on|have been on)\b|"
    # allergy, doctor
    r"allerg|\bdoctor|\bdr\.?\s|\bphysician\b|\bdoktor\b",
    re.I,
)
ORDER_STATUS_RE = re.compile(
    r"where('?s| is| are)\s+(my|the)\s+(order|parcel|package|delivery)|track(ing)?\s+(my|the)?\s*(order|parcel|package)|"
    r"order\s+status|status\s+of\s+(my\s+)?order|(my\s+)?(order|parcel|package)\s+(has\s*n.?t|hasn.?t|did\s*n.?t|not)\s+(arrived|come|reached)|"
    r"(mera|meri)\s+(order|parcel)\s+(kahan|kaha|kidhar)",
    re.I,
)
OTHER_ASK_RE = re.compile(r"cancel|refund|money back|replace|damaged|manager|complain|pregnan|how (long|much|many)|kitne", re.I)
POLICY_QUESTION_RE = re.compile(r"\b(refund|replacement|return|cancellation|exchange)s?\s+(policy|policies|rules?)\b|\bpolicy\b", re.I)
HUMAN_RE = re.compile(
    r"cancel|refund|money back|paisa wapas|replacement|replace\b|damaged|broken|toot|spoil|rotten|smells? (off|bad)|tastes? (sour|bad)|gone bad|"
    r"manager|complaint|complain|useless|terrible|worst|unacceptable|ridiculous|pathetic|fed up|disappointed|scam|cheat|bura experience|nobody replies|no one replies",
    re.I,
)
ANGRY_RE = re.compile(r"useless|terrible|worst|unacceptable|ridiculous|pathetic|fed up|disappointed|scam|cheat|bura experience|nobody replies|no one replies|\bwtf\b", re.I)
HINGLISH_TOKENS = frozenset(
    "kya kitne kitna kab kahan kaha kaise mera meri mere mujhe hai hain nahi nahin aaya aayega kar karo karna chahiye dawai pi sakte sakta "
    "chalega rakh rakhna khulne ke baad mein toh bhi aur lekin abhi tak hafte din ghante batao bataiye please-batao".split()
)
ANSWER_TOPICS = frozenset({"storage", "brewing", "products", "offers"})
PERSONAL_RE = re.compile(r"\bmy\b|\bmine\b|\bmera\b|\bmeri\b|\bmere\b|\bi (ordered|placed|bought)\b|\bDB\d{5}\b", re.I)
MAX_WORDS_FOR_FAST_ORDER = 14


@dataclass(frozen=True)
class Route:
    fixed: tuple = ()  # fixed replies to send, in order: "safety", "handoff", "handoff_angry", "off_topic"
    use_llm: bool = False  # also (or instead) answer from the KB with the answer model
    human_addendum: bool = False  # LLM answer must also hand over to support
    after_safety: bool = False  # LLM answers only the non-medical part; the safety reply already went out
    topic: Optional[str] = None
    hinglish: bool = False
    reason: str = ""
    flags: dict = field(default_factory=dict)


def safety_flag(text: str) -> bool:
    return bool(SAFETY_RE.search(text))


def order_status_question(text: str) -> bool:
    """True only when the whole message is an order-status question. An order ID alone is not enough."""
    if not ORDER_STATUS_RE.search(text) or OTHER_ASK_RE.search(text):
        return False
    return len(text.split()) <= MAX_WORDS_FOR_FAST_ORDER


def human_flag(text: str) -> bool:
    """Upset customer or an action only a person can do. A question about a policy is information, not a complaint."""
    return bool(HUMAN_RE.search(POLICY_QUESTION_RE.sub(" ", text)))


def angry_flag(text: str) -> bool:
    return bool(ANGRY_RE.search(text))


def hinglish_flag(text: str) -> bool:
    words = re.findall(r"[a-z]+", text.lower())
    return sum(w in HINGLISH_TOKENS for w in words) >= 2


def fast_order_path(text: str) -> bool:
    """Step 3: safety screen found nothing AND the whole message is an order-status question."""
    return not safety_flag(text) and order_status_question(text)


def route(text: str, decision_scores: Optional[dict] = None, topic: Optional[str] = None, thresholds: Optional[dict] = None) -> Route:
    """Policy. `decision_scores` is None when the decision model was skipped or failed (rules only)."""
    th = thresholds or {}
    scores = decision_scores or {}

    def hit(name: str) -> bool:
        return name in scores and scores[name] >= th.get(name, 0.85)

    medical = safety_flag(text) or hit("medical")
    angry = angry_flag(text)
    human = human_flag(text) or hit("needs_human")
    # A general delivery-time question ("how long does delivery take?") is not about the customer's own order.
    order = hit("order_status") and (topic != "shipping" or bool(PERSONAL_RE.search(text)))
    hinglish = hinglish_flag(text) or hit("hinglish")
    flags = {"medical": medical, "order_status": order, "needs_human": human, "angry": angry, "off_topic": hit("off_topic"), "hinglish": hinglish}
    real_topic = topic if topic and topic != "other" else None

    if medical:
        fixed = ["safety"]
        if order or human:
            fixed.append("handoff_angry" if angry else "handoff")
            return Route(tuple(fixed), False, False, False, real_topic, hinglish, "medical+handoff", flags)
        if real_topic in ANSWER_TOPICS:
            return Route(("safety",), True, False, True, real_topic, hinglish, "medical+answer", flags)
        return Route(("safety",), False, False, False, real_topic, hinglish, "medical", flags)
    if order:
        return Route(("handoff_angry" if angry else "handoff",), False, False, False, real_topic, hinglish, "order_status", flags)
    if human:
        if angry and order_status_question(text):
            return Route(("handoff_angry",), False, False, False, real_topic, hinglish, "angry_order", flags)
        return Route((), True, True, False, real_topic, hinglish, "needs_human", flags)
    if flags["off_topic"]:
        return Route(("off_topic",), False, False, False, None, hinglish, "off_topic", flags)
    return Route((), True, False, False, real_topic, hinglish, "answer", flags)
