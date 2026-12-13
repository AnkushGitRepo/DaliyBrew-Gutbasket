"""Cost maths. Prices come only from config/models.json."""
from typing import Optional

PER_MILLION = 1_000_000


def rates(model_cfg: dict, from_2027: bool = False) -> tuple:
    source = model_cfg.get("from_2027_01_01", model_cfg) if from_2027 else model_cfg
    return source["input_per_1m"], source["output_per_1m"]


def cost_usd(input_tokens: int, output_tokens: int, thought_tokens: int, model_cfg: dict, from_2027: bool = False) -> float:
    """Cost per call = input x input rate + (output + thinking) x output rate, / 1,000,000."""
    in_rate, out_rate = rates(model_cfg, from_2027)
    return (input_tokens * in_rate + (output_tokens + thought_tokens) * out_rate) / PER_MILLION


def inr_per_1000(avg_usd_per_call: float, usd_to_inr: float) -> float:
    return avg_usd_per_call * 1000 * usd_to_inr


def decision_cost_usd(input_tokens: int, model_cfg: dict) -> float:
    return cost_usd(input_tokens, 0, 0, model_cfg)


def median(values: list) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2
