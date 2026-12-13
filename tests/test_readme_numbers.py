"""The README's decimal numbers must exist in a file under results/ or config/. A typo or a stale figure fails this test."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
# Numbers that are inputs or definitions, not measurements.
ALLOWED = {"0.85", "0.2", "0.5", "0.60", "0.25", "0.10", "0.75", "3.75", "0.00", "1.50", "7.50", "0.80", "0.20", "0.40"}


def corpus() -> str:
    parts = []
    for base in ("results", "config"):
        for path in (ROOT / base).rglob("*"):
            if path.suffix in (".json", ".md", ".txt") and path.is_file():
                parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


def table_decimals() -> set:
    found = set()
    for line in README.splitlines():
        if line.startswith("|"):
            found |= set(re.findall(r"(?<![\w.])\d+\.\d+(?![\w.])", line))
    return found


def test_every_decimal_in_a_readme_table_is_traceable_to_results():
    text = corpus()
    missing = sorted(n for n in table_decimals() - ALLOWED if n not in text)
    assert missing == [], f"README table numbers with no source in results/ or config/: {missing}"


def test_readme_tables_were_not_emptied():
    assert len(table_decimals()) > 30
