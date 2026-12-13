"""Total API spend for this project, from the files in the repo. Logged calls are summed exactly; items that were not logged are listed as
estimates. Run from the repo root: python scripts/spend.py  (writes results/spend.json)."""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "config/models.json").read_text(encoding="utf-8"))
RATE = cfg["usd_to_inr"]
BUDGET_INR = 200


def total(pattern: str, key: str = "cost_usd") -> float:
    return sum(json.loads(Path(p).read_text(encoding="utf-8"))[key] for p in glob.glob(str(ROOT / pattern), recursive=True))


baseline_run = sum((x["input_tokens"] * 0.75 + x["output_tokens"] * 3.75) / 1e6 for x in json.loads((ROOT / "results_baseline.json").read_text(encoding="utf-8")))
routing_cache = json.loads((ROOT / "results/routing_decisions.json").read_text(encoding="utf-8"))
routing = sum(v["input_tokens"] for k, v in routing_cache.items() if k != "_key") * 0.10 / 1e6
logged = {
    "benchmark and iteration runs (results/raw)": total("results/raw/*.json"),
    "LLM-judge calls (results/**/judge)": total("results/**/judge/*.json"),
    "starter baseline.py run (results_baseline.json)": baseline_run,
    "routing-test decision calls (20 messages)": routing,
}
images = cfg["models"]["image"]
estimated = {
    "3 generated images (2 bottles at 1K, 1 layered poster at 2K), at documented per-image prices": 2 * images["usd_per_image_1k"] + 2 * images["usd_per_image_2k"],
    "development smoke calls and dev-set runs (about 60 calls, upper estimate)": 0.03,
}
exact, est = sum(logged.values()), sum(estimated.values())
out = {
    "usd_to_inr": RATE, "budget_inr": BUDGET_INR,
    "logged_usd": {k: round(v, 4) for k, v in logged.items()}, "estimated_usd": {k: round(v, 4) for k, v in estimated.items()},
    "total_usd": round(exact + est, 4), "total_inr": round((exact + est) * RATE, 1), "logged_inr": round(exact * RATE, 1),
    "note": "Everything is billed at paid prices even if some calls ran inside a free-tier allowance. Image prices come from a page summary.",
}
(ROOT / "results/spend.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=2, ensure_ascii=False))
