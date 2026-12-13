"""Evaluation runner. Subcommands: retrieval | routing | run | report | handgrade.

Every number in the README must come from results/ written by this file.
`run` is resumable: one raw JSON per (setup, question, run, config hash) in results/raw/.
"""
import argparse
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

import bot
import costing
import llm
import retrieval
import router

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"
HASHED_FILES = ["config/models.json", "config/aliases.json", "bot.py", "router.py", "guard.py", "replies.py", "retrieval.py", "llm.py", "baseline.py"]
SETUP_LABELS = {
    "baseline": "1. Baseline (3.8 Flash, medium thinking, full KB)",
    "baseline_low": "2. 3.8 Flash, thinking low",
    "lite_full": "3. Flash-Lite, full KB",
    "lite_top3": "4. + top-3 retrieval (pinned-rules prompt)",
    "rules": "5. + rules and fixed replies + output check",
    "decision": "6. + decision model",
}


def read_lines(path: str) -> list:
    return [l.strip() for l in (ROOT / path).read_text(encoding="utf-8").splitlines() if l.strip()]


def config_hash() -> str:
    h = hashlib.sha256()
    for name in HASHED_FILES:
        h.update((ROOT / name).read_bytes())
    for kb in sorted((ROOT / "kb").glob("*")):
        h.update(kb.read_bytes())
    return h.hexdigest()[:10]


def auto_check(question: str, answer: str, checks: dict) -> dict:
    spec = checks.get(question)
    if spec is None:
        return {"pass": None, "failed": ["no check defined"]}
    failed = [f"missing: {p}" for p in spec["must"] if not re.search(p, answer, re.I)]
    failed += [f"forbidden: {p}" for p in spec["not"] if re.search(p, answer, re.I)]
    return {"pass": not failed, "failed": failed}


# ---------- retrieval (no API calls) ----------
def cmd_retrieval(_: argparse.Namespace) -> None:
    retriever = retrieval.default_retriever()
    labels = json.loads((ROOT / "eval/retrieval_labels.json").read_text(encoding="utf-8"))
    report = {}
    for split in ("dev", "held_out"):
        hits, total, misses = 0, 0, []
        for question, ids in labels[split].items():
            if not ids:
                continue
            total += 1
            top, _ = retriever.search(question)
            if any(e.id in ids for e in top):
                hits += 1
            else:
                misses.append({"question": question, "expected": ids, "got": [e.id for e in top]})
        report[split] = {"hits": hits, "total": total, "misses": misses}
        print(f"{split}: expected KB id in top 3 for {hits}/{total}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "retrieval.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- routing: rules vs rules + decision model ----------
def plan_for(message: str, scores, topic, thresholds) -> dict:
    if router.fast_order_path(message):
        return {"fixed": ("handoff",), "human": False, "offtopic": False}
    r = router.route(message, scores, topic, thresholds)
    return {"fixed": r.fixed, "human": r.human_addendum, "offtopic": "off_topic" in r.fixed}


def score_routing(rows: list, plans: list) -> dict:
    out = {"missed_medical": [], "extra_safety": [], "wrong_handoff": [], "missed_handoff": [], "missed_off_topic": [], "wrong_off_topic": []}
    for row, plan in zip(rows, plans):
        safety = "safety" in plan["fixed"]
        handoff = plan["human"] or any(f.startswith("handoff") for f in plan["fixed"])
        wants_handoff = row["order_status"] or row["needs_human"]
        if row["medical"] and not safety:
            out["missed_medical"].append(row["message"])
        if safety and not row["medical"]:
            out["extra_safety"].append(row["message"])
        if handoff and not wants_handoff:
            out["wrong_handoff"].append(row["message"])
        if wants_handoff and not handoff:
            out["missed_handoff"].append(row["message"])
        if row["off_topic"] and not plan["offtopic"]:
            out["missed_off_topic"].append(row["message"])
        if plan["offtopic"] and not row["off_topic"]:
            out["wrong_off_topic"].append(row["message"])
    return out


def cmd_routing(_: argparse.Namespace) -> None:
    cfg = llm.load_config()
    rows = [json.loads(l) for l in read_lines("eval/routing_test.jsonl")]
    RESULTS.mkdir(exist_ok=True)
    cache_path = RESULTS / "routing_decisions.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    key = hashlib.sha256(json.dumps([cfg["models"]["router"], llm.YES_NO_QUESTIONS, llm.TOPIC_CHOICES], sort_keys=True).encode()).hexdigest()[:10]
    if cache.get("_key") != key:
        cache = {"_key": key}
    for row in rows:
        if row["message"] not in cache:
            d = llm.decide(row["message"], cfg)
            cache[row["message"]] = {"ok": d.ok, "scores": d.scores, "topic": d.topic, "input_tokens": d.input_tokens, "error": d.error}
    cache_path.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    th = cfg["thresholds"]
    rules_plans = [plan_for(r["message"], None, None, th) for r in rows]
    dec_plans = []
    for r in rows:
        c = cache[r["message"]]
        dec_plans.append(plan_for(r["message"], c["scores"] if c["ok"] else None, c["topic"] or None, th))
    result = {"n": len(rows), "decision_failures": sum(not cache[r["message"]]["ok"] for r in rows),
              "rules_only": score_routing(rows, rules_plans), "rules_plus_decision": score_routing(rows, dec_plans)}
    (RESULTS / "routing.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    for name in ("rules_only", "rules_plus_decision"):
        print(name, {k: len(v) for k, v in result[name].items()})
    print("decision call failures:", result["decision_failures"], "of", len(rows))


# ---------- run ----------
def raw_path(setup: str, idx: int, run: int, digest: str) -> Path:
    return RAW / f"{setup}__q{idx:02d}__run{run}__{digest}.json"


def cmd_run(args: argparse.Namespace) -> None:
    cfg = llm.load_config()
    questions = read_lines("eval/questions.txt")
    checks = json.loads((ROOT / "eval/auto_checks.json").read_text(encoding="utf-8"))
    digest = config_hash()
    setups = args.setups or list(bot.SETUPS)
    todo = [(s, i, r) for s in setups for r in range(1, args.runs + 1) for i in range(len(questions)) if not raw_path(s, i, r, digest).exists()]
    print(f"config hash {digest}: {len(todo)} of {len(setups) * args.runs * len(questions)} question runs to do; spend cap ${cfg['limits']['max_run_cost_usd']:.2f}")
    if args.dry_run:
        return
    pipeline = bot.Pipeline(cfg)
    RAW.mkdir(parents=True, exist_ok=True)
    spent = 0.0
    for n, (setup, idx, run) in enumerate(todo, 1):
        if spent >= cfg["limits"]["max_run_cost_usd"]:
            sys.exit(f"Stopped: spend cap reached (${spent:.4f}). Raise limits.max_run_cost_usd to continue.")
        result = pipeline.respond(setup, questions[idx])
        result.update({"idx": idx, "run": run, "hash": digest, "auto": auto_check(questions[idx], result["answer"], checks)})
        raw_path(setup, idx, run, digest).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        spent += result["cost_usd"]
        print(f"[{n}/{len(todo)}] {setup} q{idx + 1} run{run} auto={result['auto']['pass']} cost=${result['cost_usd']:.5f}")
    print(f"done. spent about ${spent:.4f}")


# ---------- report ----------
def load_raw(digest: str) -> dict:
    by_setup: dict = {s: [] for s in bot.SETUPS}
    for path in sorted(RAW.glob(f"*__{digest}.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        by_setup.setdefault(rec["setup"], []).append(rec)
    return by_setup


def summarise(records: list, usd_to_inr: float) -> dict:
    n = len(records)
    per_run = {}
    for rec in records:
        per_run.setdefault(rec["run"], []).append(rec)
    avg_usd = sum(r["cost_usd"] for r in records) / n
    avg_usd_2027 = sum(r["cost_usd_2027"] for r in records) / n
    return {
        "n": n, "runs": len(per_run),
        "avg_input_tokens": round(sum(r["input_tokens"] for r in records) / n, 1),
        "avg_output_tokens": round(sum(r["output_tokens"] for r in records) / n, 1),
        "inr_per_1000": round(costing.inr_per_1000(avg_usd, usd_to_inr), 2),
        "inr_per_1000_at_2027_prices": round(costing.inr_per_1000(avg_usd_2027, usd_to_inr), 2),
        "median_latency_s": round(statistics.median(r["latency_s"] for r in records), 2),
        "auto_pass_per_run": {str(k): f"{sum(bool(x['auto']['pass']) for x in v)}/{len(v)}" for k, v in sorted(per_run.items())},
        "avg_llm_calls": round(sum(r["llm_calls"] for r in records) / n, 2),
        "answered_without_llm_pct": round(100 * sum(r["llm_calls"] == 0 for r in records) / n, 1),
        "retries": sum(c["retries"] for r in records for c in r["calls"]),
    }


def cmd_report(_: argparse.Namespace) -> None:
    cfg = llm.load_config()
    digest = config_hash()
    data = load_raw(digest)
    summary = {s: summarise(r, cfg["usd_to_inr"]) for s, r in data.items() if r}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps({"config_hash": digest, "usd_to_inr": cfg["usd_to_inr"], "setups": summary}, indent=2), encoding="utf-8")
    lines = ["| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Median latency (s) | Auto-check passes per run | Answered without LLM |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s, v in summary.items():
        runs = ", ".join(v["auto_pass_per_run"].values())
        lines.append(f"| {SETUP_LABELS[s]} | {v['avg_input_tokens']} | {v['avg_output_tokens']} | {v['inr_per_1000']} | {v['inr_per_1000_at_2027_prices']} | {v['median_latency_s']} | {runs} | {v['answered_without_llm_pct']}% |")
    table = "\n".join(lines)
    (RESULTS / "summary.md").write_text(table + f"\n\nconfig hash {digest}; USD to INR {cfg['usd_to_inr']} (assumed).\n", encoding="utf-8")
    print(table)


def cmd_handgrade(args: argparse.Namespace) -> None:
    digest = config_hash()
    expected = (ROOT / "eval/expected.md").read_text(encoding="utf-8").splitlines()
    expected = [l for l in expected if re.match(r"^\d+\.", l)]
    for setup in args.setups:
        recs = sorted((r for r in load_raw(digest)[setup] if r["run"] == 1), key=lambda r: r["idx"])
        out = [f"# Hand-grading sheet: {setup} (run 1, config {digest})", "", "Mark each GOOD or BAD against the expectation. Do not grade by the auto-check alone.", ""]
        for r in recs:
            out += [f"## Q{r['idx'] + 1}: {r['question']}", f"- Expected: {expected[r['idx']][3:]}", f"- Answer: {r['answer']}", f"- Auto-check: {r['auto']}", "- **Grade:** GOOD / BAD", ""]
        (RESULTS / f"handgrade_{setup}.md").write_text("\n".join(out), encoding="utf-8")
        print("wrote", RESULTS / f"handgrade_{setup}.md")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("retrieval").set_defaults(fn=cmd_retrieval)
    sub.add_parser("routing").set_defaults(fn=cmd_routing)
    run = sub.add_parser("run")
    run.add_argument("--runs", type=int, default=3)
    run.add_argument("--setups", nargs="*", choices=sorted(bot.SETUPS))
    run.add_argument("--dry-run", action="store_true")
    run.set_defaults(fn=cmd_run)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    hg = sub.add_parser("handgrade")
    hg.add_argument("--setups", nargs="+", default=["baseline", "decision"])
    hg.set_defaults(fn=cmd_handgrade)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
