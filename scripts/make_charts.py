"""Charts for docs/ARCHITECTURE.md, drawn as plain SVG from the stored results (no plotting dependency).
Run from the repo root: python scripts/make_charts.py   (reads results/summary.json and the raw runs it names)"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import evaluate  # noqa: E402

OUT = ROOT / "docs" / "diagrams"
INK, MUTED, GRID = "#1f1a17", "#6b625b", "#e6dfd8"
COLORS = {"input": "#c9a27e", "thinking": "#b4521a", "visible": "#2b7a5a", "router": "#5b6fb5"}
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"
LABELS = {"baseline": "1 Baseline", "baseline_low": "2 Thinking low", "lite_full": "3 Flash-Lite", "lite_full_opt": "4 Pinned prompt",
          "lite_top3": "5 Top-3 retrieval", "rules": "6 Rules + checks", "decision": "7 Decision model"}


def svg(width: int, height: int, body: str, title: str) -> str:
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}' width='{width}' height='{height}' role='img' aria-label='{title}' {FONT}>"
            f"<rect width='{width}' height='{height}' fill='white'/>{body}</svg>")


def text(x, y, s, size=13, anchor="start", fill=INK, weight="400"):
    return f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' fill='{fill}' font-weight='{weight}'>{s}</text>"


def cost_chart(summary: dict) -> str:
    rows = [(k, v) for k, v in summary["setups"].items() if k in LABELS]
    top = max(v["inr_per_1000_at_2027_prices"] for _, v in rows)
    left, bar_h, gap, width, usable = 150, 26, 14, 880, 520
    body = text(20, 28, "Estimated cost per 1,000 questions (Rs), paid prices", 16, weight="700")
    body += text(20, 48, "Solid bar: price today. Dashed extension: the same setup at gemini-3.8-flash's doubled price from 2027-01-01 (setups 1 and 2 only).", 12, fill=MUTED)
    for i, (k, v) in enumerate(rows):
        y = 70 + i * (bar_h + gap)
        now, later = v["inr_per_1000"], v["inr_per_1000_at_2027_prices"]
        body += text(left - 10, y + 18, LABELS[k], 13, "end")
        body += f"<rect x='{left}' y='{y}' width='{max(now / top * usable, 2):.1f}' height='{bar_h}' rx='3' fill='{COLORS['thinking'] if k == 'baseline' else COLORS['visible']}'/>"
        if later > now:
            body += f"<rect x='{left + now / top * usable:.1f}' y='{y}' width='{(later - now) / top * usable:.1f}' height='{bar_h}' rx='3' fill='#e9c7b1' stroke='{COLORS['thinking']}' stroke-dasharray='4 3'/>"
        body += text(left + later / top * usable + 8, y + 18, f"{now:.2f}" + (f"  ({later:.2f} in 2027)" if later > now else ""), 12, fill=INK, weight="600")
    height = 70 + len(rows) * (bar_h + gap) + 20
    return svg(width, height, body, "Cost per 1,000 questions by setup")


def token_chart(digest: str) -> str:
    data = evaluate.load_raw(digest)
    groups = []
    for key in ("baseline", "baseline_low", "lite_full", "lite_top3"):
        calls = [c for r in data[key] for c in r["calls"] if c["kind"] == "answer"]
        groups.append((LABELS[key], statistics.mean(c["input_tokens"] for c in calls), statistics.mean(c["thought_tokens"] for c in calls),
                       statistics.mean(c["output_tokens"] for c in calls)))
    top = max(g[1] + g[2] + g[3] for g in groups)
    left, bar_h, gap, width, usable = 150, 30, 22, 880, 520
    body = text(20, 28, "Where the tokens go in one answer call (mean per call)", 16, weight="700")
    legend_x = 20
    for name, color in (("input (prompt + KB)", COLORS["input"]), ("hidden thinking", COLORS["thinking"]), ("visible answer", COLORS["visible"])):
        body += f"<rect x='{legend_x}' y='42' width='12' height='12' fill='{color}'/>" + text(legend_x + 18, 53, name, 12, fill=MUTED)
        legend_x += 190
    for i, (label, inp, think, vis) in enumerate(groups):
        y = 74 + i * (bar_h + gap)
        body += text(left - 10, y + 20, label, 13, "end")
        x = left
        for value, color in ((inp, COLORS["input"]), (think, COLORS["thinking"]), (vis, COLORS["visible"])):
            w = value / top * usable
            if w > 0:
                body += f"<rect x='{x:.1f}' y='{y}' width='{w:.1f}' height='{bar_h}' fill='{color}'/>"
            x += w
        body += text(x + 8, y + 20, f"in {inp:.0f} | thinking {think:.0f} | visible {vis:.0f}", 12, fill=INK)
    height = 74 + len(groups) * (bar_h + gap) + 16
    return svg(width, height, body, "Token composition per answer call")


def main() -> None:
    summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cost-by-setup.svg").write_text(cost_chart(summary), encoding="utf-8")
    (OUT / "token-composition.svg").write_text(token_chart(summary["config_hash"]), encoding="utf-8")
    print("wrote", sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
