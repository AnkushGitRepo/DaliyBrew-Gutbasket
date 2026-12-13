"""The README's decimal numbers must exist in a file under results/ or config/. A typo or a stale figure fails this test."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import json

DOCS = ["README.md", "docs/ARCHITECTURE.md"]
# Numbers that are inputs or definitions, not measurements.
ALLOWED = {"3.11", "0.85", "0.2", "0.5", "0.60", "0.25", "0.10", "0.75", "3.75", "0.00", "1.50", "7.50", "0.80", "0.20", "0.40"}


def corpus() -> str:
    parts = []
    for base in ("results", "config"):
        for path in (ROOT / base).rglob("*"):
            if path.suffix in (".json", ".md", ".txt") and path.is_file():
                parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


def derived() -> set:
    """Numbers that are arithmetic on stored results: step changes between consecutive setups, and the router's rupees per 1,000 messages."""
    summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))["setups"]
    costs = [v["inr_per_1000"] for v in summary.values()]
    out = {f"{abs(b - a):.2f}" for a, b in zip(costs, costs[1:])}
    d = summary["decision"]
    out.add(f"{d['router_cost_share_pct'] / 100 * d['inr_per_1000']:.2f}") if "router_cost_share_pct" in d else None
    return out


def table_decimals(doc: str = "README.md") -> set:
    found = set()
    for line in (ROOT / doc).read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            found |= set(re.findall(r"(?<![\w.])\d+\.\d+(?![\w.])", line))
    return found


def test_every_decimal_in_a_doc_table_is_traceable_to_results():
    text = corpus()
    for doc in DOCS:
        missing = sorted(n for n in table_decimals(doc) - ALLOWED - derived() if n not in text)
        assert missing == [], f"{doc}: table numbers with no source in results/ or config/: {missing}"


def test_readme_tables_were_not_emptied():
    assert len(table_decimals()) > 30
