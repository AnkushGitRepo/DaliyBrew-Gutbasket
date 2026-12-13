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
    latency_s: float  # the successful attempt only; retry waits are excluded
    wait_s: float  # time spent sleeping between retries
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
    return type(error).__name__ in ("ConnectError", "ReadTimeout", "ConnectTimeout", "RemoteProtocolError")


def make_client(api_version: Optional[str] = None) -> Any:
    from google import genai

    load_env()
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
    options = {"api_version": api_version} if api_version else None
    return genai.Client(http_options=options)


def ask(role: str, system: str, user: str, config: Optional[dict] = None, client: Any = None) -> LLMResult:
    """One answer call via interactions.create. `role` is a key under models in config/models.json."""
    cfg = config or load_config()
    model_cfg = cfg["models"][role]
    client = client or make_client()
    retry = cfg["retry"]
    generation_config = {
        "thinking_level": model_cfg["thinking_level"],
        "max_output_tokens": model_cfg["max_output_tokens"],
    }
    wait_s = 0.0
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
            retries=attempt,
            model=model_cfg["id"],
            thinking_level=model_cfg["thinking_level"],
            status=str(interaction.status),
        )
    raise RuntimeError("unreachable")
