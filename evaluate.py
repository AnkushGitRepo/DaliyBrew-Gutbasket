"""Evaluation runner. Subcommands: retrieval | routing | run | report | handgrade | grades.

Every number in the README must come from results/ written by this file.
`run` is resumable: one raw JSON per (setup, question, run, config hash) in results/raw/.
"""
import argparse
import hashlib
import json
import os
import random
import re
import statistics
import sys
from pathlib import Path
from typing import Optional

import bot
import costing
import llm
import retrieval
import router

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"
# Files whose content changes an answer or its cost. Editing evaluate.py, auto_checks.json or limits does NOT invalidate paid results:
# checks are re-applied at report time and the spend cap lives outside the hash.
CODE_FILES = ["config/aliases.json", "bot.py", "router.py", "guard.py", "replies.py", "retrieval.py", "llm.py", "baseline.py", "costing.py"]
EVAL_SETS = {
    "main": {"questions": "eval/questions.txt", "expected": "eval/expected.md", "checks": "eval/auto_checks.json", "labels": "eval/retrieval_labels.json"},
    "v3": {"questions": "eval/questions_v3.txt", "expected": "eval/expected_v3.md", "checks": "eval/auto_checks_v3.json", "labels": "eval/retrieval_labels_v3.json"},
    "v2": {"questions": "eval/questions_v2.txt", "expected": "eval/expected_v2.md", "checks": "eval/auto_checks_v2.json", "labels": "eval/retrieval_labels_v2.json"},
}
ACTIVE = dict(EVAL_SETS["main"])  # which question set and files the current command uses; changed by configure()
HASH_OVERRIDE: Optional[str] = None  # read results recorded under this hash (for example a tagged benchmark) instead of the current code's hash


def configure(set_name: str, out: str, hash_override: Optional[str] = None) -> None:
    """Pick the question set, the folder the summaries, judge verdicts and grading sheets are written to, and optionally a recorded hash."""
    global RESULTS, HASH_OVERRIDE
    HASH_OVERRIDE = hash_override
    ACTIVE.clear()
    ACTIVE.update(EVAL_SETS[set_name])
    RESULTS = (ROOT / out).resolve()
    RESULTS.mkdir(parents=True, exist_ok=True)
SETUP_LABELS = {
    "baseline": "1. Baseline (3.8 Flash, medium thinking, full KB)",
    "baseline_low": "2. 3.8 Flash, thinking low",
    "lite_full": "3. Flash-Lite, full KB (baseline prompt)",
    "lite_full_opt": "4. + pinned-rules, concise prompt (full KB)",
    "lite_top3": "5. + top-3 retrieval",
    "rules": "6. + rules, fixed replies, output checks",
    "decision": "7. + decision model",
    "decision_boost_only": "7b. ablation: decision model, topic boost as first benchmarked",
    "decision_en_facts": "7c. ablation: iteration-2 Hinglish handling (English KB sentences, no language nudge)",
}
JUDGE_SYSTEM = (
    "You grade one answer from a customer-support bot for a coffee brand. You are given the customer's message, a one-line description of what a good "
    "answer must include and must not include, and the bot's answer. Grade GOOD only if the answer meets every MUST, breaks no MUST NOT, is in the "
    "customer's language when that is specified, and is polite and accurate. Otherwise grade BAD. Reply with exactly one line: GOOD or BAD, then a dash "
    "and a reason of at most 20 words."
)
GRADE_LINE = re.compile(r"### (G\d+)\b(?:(?!### G)[\s\S])*?\*\*Grade:\*\*\s*(GOOD|BAD)\b", re.I)


def read_lines(path: str) -> list:
    return [l.strip() for l in (ROOT / path).read_text(encoding="utf-8").splitlines() if l.strip()]


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def semantic_config(cfg: dict) -> dict:
    return {"models": {k: v for k, v in cfg["models"].items() if k != "image"}, "thresholds": cfg["thresholds"], "retry": cfg["retry"], "max_input_chars": cfg["limits"]["max_input_chars"]}


def config_hash(cfg: Optional[dict] = None) -> str:
    if HASH_OVERRIDE:
        return HASH_OVERRIDE
    h = hashlib.sha256()
    h.update(json.dumps(semantic_config(cfg or llm.load_config()), sort_keys=True).encode())
    for name in CODE_FILES + [ACTIVE["questions"]]:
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
    labels = json.loads((ROOT / ACTIVE["labels"]).read_text(encoding="utf-8"))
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
    report["chance_level_top3_of_n"] = round(3 / len(retriever.entries), 3)
    write_atomic(RESULTS / "retrieval.json", json.dumps(report, indent=2, ensure_ascii=False))


# ---------- routing: rules vs rules + decision model ----------
def plan_for(message: str, scores: Optional[dict], topic: Optional[str], thresholds: dict) -> dict:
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
    cache_path = RESULTS / "routing_decisions.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    key = hashlib.sha256(json.dumps([cfg["models"]["router"], llm.YES_NO_QUESTIONS, llm.TOPIC_CHOICES], sort_keys=True).encode()).hexdigest()[:10]
    if cache.get("_key") != key:
        cache = {"_key": key}
    client = llm.make_client(cfg["models"]["router"]["api_version"], cfg["models"]["router"]["timeout_s"])
    for row in rows:
        if row["message"] in cache and cache[row["message"]]["ok"]:
            continue  # failures are never cached: they are retried
        d = llm.decide(row["message"], cfg, client=client)
        cache[row["message"]] = {"ok": d.ok, "scores": d.scores, "topic": d.topic, "input_tokens": d.input_tokens, "error": d.error}
        write_atomic(cache_path, json.dumps(cache, indent=2, ensure_ascii=False))
    th = cfg["thresholds"]
    rules_plans = [plan_for(r["message"], None, None, th) for r in rows]
    dec_plans = [plan_for(r["message"], cache[r["message"]]["scores"] if cache[r["message"]]["ok"] else None,
                          cache[r["message"]]["topic"] or None, th) for r in rows]
    result = {"n": len(rows), "decision_failures": sum(not cache[r["message"]]["ok"] for r in rows),
              "rules_only": score_routing(rows, rules_plans), "rules_plus_decision": score_routing(rows, dec_plans)}
    write_atomic(RESULTS / "routing.json", json.dumps(result, indent=2, ensure_ascii=False))
    for name in ("rules_only", "rules_plus_decision"):
        print(name, {k: len(v) for k, v in result[name].items()})
    print("decision call failures:", result["decision_failures"], "of", len(rows))


# ---------- run ----------
def raw_path(setup: str, idx: int, run: int, digest: str) -> Path:
    return RAW / f"{setup}__q{idx:02d}__run{run}__{digest}.json"


def spent_so_far(digest: str) -> float:
    total = 0.0
    for path in RAW.glob(f"*__{digest}.json"):
        try:
            total += json.loads(path.read_text(encoding="utf-8"))["cost_usd"]
        except (ValueError, KeyError, OSError):
            continue
    return total


def cmd_run(args: argparse.Namespace) -> None:
    cfg = llm.load_config()
    questions = read_lines(ACTIVE["questions"])
    digest = config_hash(cfg)
    setups = list(dict.fromkeys(args.setups or list(bot.SETUPS)))
    # interleave: run -> question -> setup, so provider drift and a spend-cap stop do not favour one setup
    todo = [(s, i, r) for r in range(1, args.runs + 1) for i in range(len(questions)) for s in setups if not raw_path(s, i, r, digest).exists()]
    cap = cfg["limits"]["max_run_cost_usd"]
    spent = spent_so_far(digest)
    print(f"config hash {digest}: {len(todo)} of {len(setups) * args.runs * len(questions)} question runs to do; spent so far ${spent:.4f}; cap ${cap:.2f}")
    if args.dry_run:
        return
    pipeline = bot.Pipeline(cfg)
    failures = 0
    for n, (setup, idx, run) in enumerate(todo, 1):
        if spent >= cap:
            sys.exit(f"Stopped: cumulative spend ${spent:.4f} reached the cap. Raise limits.max_run_cost_usd (this does not change the config hash) to continue.")
        try:
            result = pipeline.respond(setup, questions[idx])
        except RuntimeError as error:  # persistent API failure: skip, it will be retried on the next run
            failures += 1
            print(f"[{n}/{len(todo)}] {setup} q{idx + 1} run{run} FAILED: {error}")
            if failures >= 5:
                sys.exit("Stopped after 5 failed calls. Check the key, quota and network, then re-run (finished results are kept).")
            continue
        result.update({"idx": idx, "run": run, "hash": digest})
        write_atomic(raw_path(setup, idx, run, digest), json.dumps(result, indent=2, ensure_ascii=False))
        spent += result["cost_usd"]
        print(f"[{n}/{len(todo)}] {setup} q{idx + 1} run{run} cost=${result['cost_usd']:.5f}")
    print(f"done. cumulative spend about ${spent:.4f}")


# ---------- report ----------
def load_raw(digest: str) -> dict:
    by_setup: dict = {s: [] for s in bot.SETUPS}
    for path in sorted(RAW.glob(f"*__{digest}.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            print(f"skipping unreadable file {path.name}", file=sys.stderr)
            continue
        by_setup.setdefault(rec["setup"], []).append(rec)
    return by_setup


def summarise(records: list, usd_to_inr: float, checks: dict, expected_n: int) -> dict:
    n = len(records)
    for rec in records:
        rec["auto"] = auto_check(rec["question"], rec["answer"], checks)  # re-applied now, never read from the raw file
    per_run: dict = {}
    for rec in records:
        per_run.setdefault(rec["run"], []).append(rec)
    avg_usd = sum(r["cost_usd"] for r in records) / n
    avg_usd_2027 = sum(r["cost_usd_2027"] for r in records) / n
    latencies = [r["latency_s"] for r in records]
    llm_latencies = [r["latency_s"] for r in records if r["llm_calls"] > 0]
    calls = [c for r in records for c in r["calls"]]
    return {
        "n": n, "expected_n": expected_n, "complete": n == expected_n, "runs": len(per_run),
        "avg_input_tokens": round(sum(r["input_tokens"] for r in records) / n, 1),
        "avg_output_tokens": round(sum(r["output_tokens"] for r in records) / n, 1),
        "inr_per_1000": round(costing.inr_per_1000(avg_usd, usd_to_inr), 2),
        "inr_per_1000_at_2027_prices": round(costing.inr_per_1000(avg_usd_2027, usd_to_inr), 2),
        "mean_latency_s": round(statistics.mean(latencies), 2),
        "median_latency_s": round(statistics.median(latencies), 2),
        "mean_latency_llm_path_s": round(statistics.mean(llm_latencies), 2) if llm_latencies else None,
        "auto_pass_per_run": {str(k): f"{sum(x['auto']['pass'] is True for x in v)}/{len(v)}" for k, v in sorted(per_run.items())},
        "answered_without_llm_pct": round(100 * sum(r["llm_calls"] == 0 for r in records) / n, 1),
        "guard_dropped": sum(bool(r.get("dropped")) for r in records),
        "incomplete_or_empty_answers": sum(1 for c in calls if c["kind"] == "answer" and c.get("status") != "completed"),
        "retries": sum(c["retries"] for c in calls),
        "router_cost_share_pct": round(100 * sum(c["cost_usd"] for c in calls if c["kind"] == "decision") / max(sum(r["cost_usd"] for r in records), 1e-12), 1),
        "router_failures": sum(1 for c in calls if c["kind"] == "decision" and not c["ok"]),
    }


def load_grades() -> dict:
    path = RESULTS / "handgrades.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def cmd_report(_: argparse.Namespace) -> None:
    cfg = llm.load_config()
    digest = config_hash(cfg)
    checks = json.loads((ROOT / ACTIVE["checks"]).read_text(encoding="utf-8"))
    questions = read_lines(ACTIVE["questions"])
    data = load_raw(digest)
    summary = {}
    for setup, recs in data.items():
        if not recs:
            continue
        runs = max(r["run"] for r in recs)
        summary[setup] = summarise(recs, cfg["usd_to_inr"], checks, len(questions) * runs)
    if not summary:
        sys.exit(f"No results for config hash {digest}. Run: python evaluate.py run")
    grades = load_grades()
    judge_path_ = RESULTS / "judge.json"
    judged = json.loads(judge_path_.read_text(encoding="utf-8")) if judge_path_.exists() else {}
    judged = judged["setups"] if judged.get("config_hash") == digest else {}
    header = ("| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | "
              "Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |")
    lines = [header, "|" + " --- |" * 11]
    for s, v in summary.items():
        g = grades.get(s)
        graded = f"{g['good']}/{g['graded']}" if g else "not graded"
        j = judged.get(s)
        judged_cell = f"{j['good']}/{j['graded']}" if j else "not judged"
        llm_lat = v["mean_latency_llm_path_s"] if v["mean_latency_llm_path_s"] is not None else "n/a"
        fixed_cell = f"{v['answered_without_llm_pct']}%" if v["answered_without_llm_pct"] else "–"
        flag = "" if v["complete"] else f" **INCOMPLETE {v['n']}/{v['expected_n']}**"
        lines.append(f"| {SETUP_LABELS[s]}{flag} | {v['avg_input_tokens']} | {v['avg_output_tokens']} | {v['inr_per_1000']} | {v['inr_per_1000_at_2027_prices']} | "
                     f"{v['mean_latency_s']} / {v['median_latency_s']} | {llm_lat} | {', '.join(v['auto_pass_per_run'].values())} | {judged_cell} | {graded} | {fixed_cell} |")
    table = "\n".join(lines)
    base, mine = summary.get("baseline"), summary.get("decision")
    brief = ""
    if base and mine:
        def good_cell(setup: str) -> str:
            g = grades.get(setup)
            return f"{g['good']}/{g['graded']}" if g else "not graded yet"
        brief = ("| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |\n| --- | --- | --- | --- | --- | --- |\n"
                 + "\n".join(f"| {name} | {v['avg_input_tokens']} | {v['avg_output_tokens']} | {v['inr_per_1000']} | {v['mean_latency_s']} | {good_cell(key)} |"
                            for name, key, v in (("Baseline", "baseline", base), ("Mine (setup 7)", "decision", mine)))
                 + "\n\nOutput tokens include thinking tokens. Good answers are blind-graded (setup names hidden) by a separate agent, run 1 of each setup; see docs/grading-rubric.md.\n\n")
    note = (f"\n\n– in the last column: the setup has no rules path, so every message goes to a model.\nconfig hash {digest}; USD to INR {cfg['usd_to_inr']} (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); "
            "the quality column is the blind-graded one (docs/grading-rubric.md).\n")
    write_atomic(RESULTS / "summary.json", json.dumps({"config_hash": digest, "usd_to_inr": cfg["usd_to_inr"], "setups": summary}, indent=2))
    write_atomic(RESULTS / "summary.md", brief + "Full ablation (one change per row):\n\n" + table + note)
    print(brief + table)
    for s, v in summary.items():
        if not v["complete"]:
            print(f"WARNING: {s} has {v['n']} of {v['expected_n']} results; its averages are not comparable.", file=sys.stderr)


# ---------- blind hand grading ----------
def cmd_handgrade(args: argparse.Namespace) -> None:
    digest = config_hash()
    expected = [l for l in (ROOT / ACTIVE["expected"]).read_text(encoding="utf-8").splitlines() if re.match(r"^\d+\.", l)]
    questions = read_lines(ACTIVE["questions"])
    data = load_raw(digest)
    items = [r for s in dict.fromkeys(args.setups) for r in data.get(s, []) if r["run"] == 1]
    random.Random(7).shuffle(items)  # fixed seed; the sheet never shows which setup wrote an answer
    key, out = {}, ["# Blind hand-grading sheet", "",
                    "Grade each answer GOOD or BAD against the expectation. Replace `____` with GOOD or BAD. Do not look at results/handgrade_key.json first.", ""]
    for n, r in enumerate(items, 1):
        gid = f"G{n:03d}"
        key[gid] = {"setup": r["setup"], "idx": r["idx"]}
        exp = expected[r["idx"]] if r["idx"] < len(expected) else "(no expectation line)"
        out += [f"### {gid}", f"- Question: {questions[r['idx']]}", f"- Expected: {exp}", f"- Answer: {r['answer']}", "- **Grade:** ____", ""]
    write_atomic(RESULTS / "handgrade_sheet.md", "\n".join(out))
    write_atomic(RESULTS / "handgrade_key.json", json.dumps(key, indent=2))
    print(f"wrote {len(items)} blind items to {RESULTS / 'handgrade_sheet.md'} (key in {RESULTS / 'handgrade_key.json'})")


def judge_path(setup: str, idx: int, digest: str) -> Path:
    return RESULTS / "judge" / f"{setup}__q{idx:02d}__{digest}.json"


def parse_judge(text: str) -> Optional[str]:
    match = re.match(r"\s*(GOOD|BAD)\b", text, re.I)
    return match.group(1).upper() if match else None


def cmd_judge(args: argparse.Namespace) -> None:
    """LLM judge (run 1 of each setup, setup name hidden). A bonus signal, separate from the human blind grading."""
    cfg = llm.load_config()
    digest = config_hash(cfg)
    expected = [l for l in (ROOT / ACTIVE["expected"]).read_text(encoding="utf-8").splitlines() if re.match(r"^\d+\.", l)]
    data = load_raw(digest)
    client = llm.make_client(timeout_s=cfg["models"]["baseline_low"]["timeout_s"])
    tally: dict = {}
    for setup in args.setups or list(bot.SETUPS):
        for rec in sorted((r for r in data.get(setup, []) if r["run"] == 1), key=lambda r: r["idx"]):
            path = judge_path(setup, rec["idx"], digest)
            if not path.exists():
                prompt = f"Customer message: {rec['question']}\nWhat a good answer needs: {expected[rec['idx']]}\nBot answer: {rec['answer']}"
                result = llm.ask("baseline_low", JUDGE_SYSTEM, prompt, cfg, client=client)
                write_atomic(path, json.dumps({"setup": setup, "idx": rec["idx"], "verdict": parse_judge(result.text), "raw": result.text,
                                               "cost_usd": costing.cost_usd(result.input_tokens, result.output_tokens, result.thought_tokens, cfg["models"]["baseline_low"])}, ensure_ascii=False))
            verdict = json.loads(path.read_text(encoding="utf-8"))["verdict"]
            t = tally.setdefault(setup, {"good": 0, "graded": 0, "unparsed": 0})
            t["graded"] += verdict is not None
            t["good"] += verdict == "GOOD"
            t["unparsed"] += verdict is None
    write_atomic(RESULTS / "judge.json", json.dumps({"config_hash": digest, "judge_model": cfg["models"]["baseline_low"]["id"], "setups": tally}, indent=2))
    print(json.dumps(tally, indent=2))


def cmd_grades(_: argparse.Namespace) -> None:
    key = json.loads((RESULTS / "handgrade_key.json").read_text(encoding="utf-8"))
    sheet = (RESULTS / "handgrade_sheet.md").read_text(encoding="utf-8")
    tally: dict = {}
    for gid, grade in GRADE_LINE.findall(sheet):
        t = tally.setdefault(key[gid]["setup"], {"good": 0, "graded": 0})
        t["graded"] += 1
        t["good"] += grade.upper() == "GOOD"
    write_atomic(RESULTS / "handgrades.json", json.dumps(tally, indent=2))
    print(json.dumps(tally, indent=2), f"\nitems still ungraded: {len(key) - sum(t['graded'] for t in tally.values())}")


def main() -> None:
    os.chdir(ROOT)  # baseline.load_kb uses a relative path; never silently read an empty KB
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", dest="eval_set", choices=sorted(EVAL_SETS), default="main", help="question set (default: the original held-out set)")
    parser.add_argument("--hash", dest="hash_override", default=None, help="read results recorded under this config hash (for example 838797108f for tag benchmark-v1)")
    parser.add_argument("--out", default="results", help="folder for summaries, judge verdicts and grading sheets (raw runs always go to results/raw)")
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
    hg.add_argument("--setups", nargs="+", default=["baseline", "decision"], choices=sorted(bot.SETUPS))
    hg.set_defaults(fn=cmd_handgrade)
    sub.add_parser("grades").set_defaults(fn=cmd_grades)
    jd = sub.add_parser("judge")
    jd.add_argument("--setups", nargs="*", choices=sorted(bot.SETUPS))
    jd.set_defaults(fn=cmd_judge)
    args = parser.parse_args()
    configure(args.eval_set, args.out, args.hash_override)
    args.fn(args)


if __name__ == "__main__":
    main()
