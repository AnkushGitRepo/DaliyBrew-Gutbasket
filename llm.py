"""The only file that calls Gemini. Everything else imports from here."""
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).parent
CONFIG_PATH = ROOT / "config" / "models.json"
RETRYABLE_CODES = (429, 500, 502, 503, 504)


@dataclass(frozen=True)
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int  # visible output only
    thought_tokens: int  # billed at the output rate
    latency_s: float  # the successful attempt only
    wait_s: float  # time spent sleeping between retries
    failed_s: float  # time spent in attempts that failed and were retried
    retries: int
    model: str
    thinking_level: str
    status: str


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_env(path: Path = ROOT / ".env") -> None:
    """Minimal .env loader: KEY=VALUE lines; real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def redact(message: str) -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    return message.replace(key, "[REDACTED]") if key else message


def is_retryable(error: Exception) -> bool:
    code = getattr(error, "code", None) or getattr(error, "status_code", None)
    if isinstance(code, int):
        return code in RETRYABLE_CODES
    return isinstance(error, (TimeoutError, ConnectionError)) or type(error).__name__ in (
        "ConnectError", "ReadTimeout", "ConnectTimeout", "ReadError", "WriteTimeout", "PoolTimeout", "RemoteProtocolError", "TimeoutException")


def make_client(api_version: Optional[str] = None, timeout_s: Optional[float] = None) -> Any:
    from google import genai

    load_env()
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
    options = {}
    if api_version:
        options["api_version"] = api_version
    if timeout_s:
        options["timeout"] = int(timeout_s * 1000)  # the SDK takes milliseconds
    return genai.Client(http_options=options or None)


def ask(role: str, system: str, user: str, config: Optional[dict] = None, client: Any = None) -> LLMResult:
    """One answer call via interactions.create. `role` is a key under models in config/models.json."""
    cfg = config or load_config()
    model_cfg = cfg["models"][role]
    client = client or make_client(timeout_s=model_cfg.get("timeout_s"))
    retry = cfg["retry"]
    generation_config = {
        "thinking_level": model_cfg["thinking_level"],
        "max_output_tokens": model_cfg["max_output_tokens"],
    }
    wait_s = 0.0
    failed_s = 0.0
    for attempt in range(retry["max_retries"] + 1):
        start = time.time()
        try:
            interaction = client.interactions.create(
                model=model_cfg["id"],
                input=user,
                system_instruction=system,
                generation_config=generation_config,
                store=False,
            )
        except Exception as error:  # re-raised below with the key removed
            failed_s += time.time() - start
            if is_retryable(error) and attempt < retry["max_retries"]:
                delay = retry["base_delay_s"] * (2 ** attempt)
                time.sleep(delay)
                wait_s += delay
                continue
            raise RuntimeError(redact(f"{type(error).__name__}: {error}")[:500]) from None
        latency = time.time() - start
        usage = interaction.usage
        return LLMResult(
            text=interaction.output_text or "",
            input_tokens=usage.total_input_tokens or 0,
            output_tokens=usage.total_output_tokens or 0,
            thought_tokens=usage.total_thought_tokens or 0,
            latency_s=round(latency, 3),
            wait_s=round(wait_s, 3),
            failed_s=round(failed_s, 3),
            retries=attempt,
            model=model_cfg["id"],
            thinking_level=model_cfg["thinking_level"],
            status=str(interaction.status),
        )
    raise RuntimeError("unreachable")


@dataclass(frozen=True)
class Decision:
    ok: bool  # False on timeout/error: the caller continues with rules only
    scores: dict  # signal name -> P(yes)
    topic: str
    input_tokens: int
    latency_s: float
    error: str


YES_NO_QUESTIONS = {
    "medical": "Does the message ask about health, pregnancy, breastfeeding, an illness, a medicine or tablets, an allergy, or whether the product is safe for a person or a child?",
    "order_status": "Is the customer asking where their order or parcel is, whether it has shipped, or when it will arrive?",
    "needs_human": "Is the customer upset or complaining, or asking for something only a person can do, such as a cancellation, refund, replacement or a complaint about a damaged or spoiled product?",
    "off_topic": "Is the message unrelated to coffee, Daily Brew, brewing, products, offers or orders?",
    "hinglish": "Is the message written in Hindi or Hinglish (Hindi words in Latin letters), possibly mixed with English?",
}
TOPIC_CHOICES = {
    "storage": "storing coffee or how long it lasts",
    "brewing": "how to brew or serve coffee, grind size",
    "caffeine": "caffeine content",
    "products": "products, prices, ingredients, subscriptions",
    "offers": "discounts, coupons, offers",
    "orders": "an existing order, delivery, cancellation",
    "shipping": "shipping charges, payment methods",
    "returns": "damaged items, returns, refunds",
    "support": "contacting the support team",
    "other": "anything else",
}


def decide(text: str, config: Optional[dict] = None, client: Any = None) -> Decision:
    """One decision-model call: five yes/no signals and one topic choice. Never raises; errors mean ok=False."""
    cfg = config or load_config()
    router = cfg["models"]["router"]
    try:
        client = client or make_client(router["api_version"], timeout_s=router["timeout_s"])
    except Exception as error:  # e.g. no API key: continue with rules only
        return Decision(False, {}, "", 0, 0.0, redact(f"{type(error).__name__}: {error}")[:200])
    start = time.time()
    try:
        questions = {name: {"type": "noul", "instructions": q} for name, q in YES_NO_QUESTIONS.items()}
        questions["topic"] = {"type": "choice", "instructions": "What is the message mainly about?", "criteria": TOPIC_CHOICES}
        result = client.decisions.create(model=router["id"], input=text, questions=questions)
        scores = {name: float(result.answers[name].noul) for name in YES_NO_QUESTIONS}
        topic = str(result.answers["topic"].choice)
        tokens = int(result.usage.total_input_tokens or 0)
        return Decision(True, scores, topic, tokens, round(time.time() - start, 3), "")
    except Exception as error:  # timeout, rate limit, bad response: fall back to rules
        return Decision(False, {}, "", 0, round(time.time() - start, 3), redact(f"{type(error).__name__}: {error}")[:200])
