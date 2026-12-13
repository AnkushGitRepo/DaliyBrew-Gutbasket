"""End-to-end tests of the evaluation runner with a fake pipeline: no network, no API key, temp folders only."""
import json

import pytest

import evaluate
from llm import LLMResult

QUESTIONS = evaluate.read_lines("eval/questions.txt")


class FakePipeline:
    def __init__(self, cfg):
        self.cfg = cfg

    def respond(self, setup, text):
        call = {"kind": "answer", "model": "m", "status": "completed", "input_tokens": 100, "output_tokens": 10, "thought_tokens": 0,
                "latency_s": 0.5, "wait_s": 0.0, "failed_s": 0.0, "retries": 0, "cost_usd": 0.001, "cost_usd_2027": 0.002}
        return {"setup": setup, "question": text, "answer": "Please ask your doctor.", "route": "llm", "reason": "answer", "calls": [call],
                "llm_calls": 1, "input_tokens": 100, "output_tokens": 10, "cost_usd": 0.001, "cost_usd_2027": 0.002, "latency_s": 0.5,
                "dropped": "", "retrieved": []}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluate, "RAW", tmp_path / "raw")
    monkeypatch.setattr(evaluate, "RESULTS", tmp_path / "out")
    (tmp_path / "out").mkdir()
    monkeypatch.setattr(evaluate.bot, "Pipeline", FakePipeline)
    return tmp_path


class Args:
    def __init__(self, **kw):
        self.runs, self.setups, self.dry_run = 1, ["baseline", "rules"], False
        self.__dict__.update(kw)


def test_run_writes_one_file_per_question_setup_run_and_is_resumable(sandbox, capsys):
    evaluate.cmd_run(Args())
    files = sorted((sandbox / "raw").glob("*.json"))
    assert len(files) == 2 * len(QUESTIONS)
    first = json.loads(files[0].read_text(encoding="utf-8"))
    assert first["hash"] == evaluate.config_hash() and "idx" in first and "run" in first
    evaluate.cmd_run(Args())  # nothing left to do
    assert len(list((sandbox / "raw").glob("*.json"))) == len(files)
    assert "0 of" in capsys.readouterr().out.splitlines()[-2]


def test_run_stops_at_the_cumulative_spend_cap(sandbox, monkeypatch):
    cfg = evaluate.llm.load_config()
    cfg["limits"] = {**cfg["limits"], "max_run_cost_usd": 0.0105}  # ten fake calls at $0.001
    monkeypatch.setattr(evaluate.llm, "load_config", lambda *a, **k: cfg)
    with pytest.raises(SystemExit) as stop:
        evaluate.cmd_run(Args())
    assert "spend" in str(stop.value)
    assert len(list((sandbox / "raw").glob("*.json"))) == 11


def test_report_summarises_flags_incomplete_and_writes_both_files(sandbox, capsys):
    evaluate.cmd_run(Args(setups=["baseline"]))
    victim = sorted((sandbox / "raw").glob("*.json"))[0]
    victim.unlink()  # one result missing: the report must say so
    evaluate.cmd_report(None)
    text = (sandbox / "out" / "summary.md").read_text(encoding="utf-8")
    assert "INCOMPLETE 14/15" in text and "1. Baseline" in text
    summary = json.loads((sandbox / "out" / "summary.json").read_text(encoding="utf-8"))["setups"]["baseline"]
    assert summary["avg_input_tokens"] == 100 and summary["complete"] is False
    assert "WARNING" in capsys.readouterr().err


def test_report_without_results_exits_with_a_clear_message(sandbox):
    with pytest.raises(SystemExit) as stop:
        evaluate.cmd_report(None)
    assert "No results" in str(stop.value)


def test_judge_writes_verdicts_and_the_report_shows_them(sandbox, monkeypatch):
    evaluate.cmd_run(Args(setups=["baseline"]))
    monkeypatch.setattr(evaluate.llm, "make_client", lambda **k: None)
    monkeypatch.setattr(evaluate.llm, "ask", lambda *a, **k: LLMResult("GOOD - fine", 50, 5, 0, 0.1, 0.0, 0.0, 0, "m", "low", "completed"))
    evaluate.cmd_judge(Args(setups=["baseline"]))
    judged = json.loads((sandbox / "out" / "judge.json").read_text(encoding="utf-8"))
    assert judged["setups"]["baseline"] == {"good": 15, "graded": 15, "unparsed": 0}
    evaluate.cmd_report(None)
    assert "15/15" in (sandbox / "out" / "summary.md").read_text(encoding="utf-8")


def test_blind_sheet_hides_setups_and_grades_round_trip(sandbox):
    evaluate.cmd_run(Args(setups=["baseline", "rules"]))
    evaluate.cmd_handgrade(Args(setups=["baseline", "rules"]))
    sheet = (sandbox / "out" / "handgrade_sheet.md").read_text(encoding="utf-8")
    assert "### G001" in sheet
    lowered = sheet.lower()
    assert "baseline" not in lowered and "setup" not in lowered  # the grader must not be able to tell which version wrote an answer
    key = json.loads((sandbox / "out" / "handgrade_key.json").read_text(encoding="utf-8"))
    assert len(key) == 30 and {v["setup"] for v in key.values()} == {"baseline", "rules"}
    graded = sheet.replace("**Grade:** ____", "**Grade:** GOOD", 20).replace("**Grade:** ____", "**Grade:** BAD")
    (sandbox / "out" / "handgrade_sheet.md").write_text(graded, encoding="utf-8")
    evaluate.cmd_grades(None)
    tally = json.loads((sandbox / "out" / "handgrades.json").read_text(encoding="utf-8"))
    assert sum(t["graded"] for t in tally.values()) == 30 and sum(t["good"] for t in tally.values()) == 20


def test_retrieval_command_reports_hits_and_chance_level(sandbox):
    evaluate.cmd_retrieval(None)
    report = json.loads((sandbox / "out" / "retrieval.json").read_text(encoding="utf-8"))
    assert report["held_out"]["total"] == 13 and report["chance_level_top3_of_n"] == pytest.approx(3 / 18, abs=1e-3)


def test_configure_switches_question_set_and_output_folder(tmp_path):
    evaluate.configure("v2", str(tmp_path))
    try:
        assert evaluate.ACTIVE["questions"] == "eval/questions_v2.txt" and evaluate.RESULTS == tmp_path.resolve()
        assert len(evaluate.read_lines(evaluate.ACTIVE["questions"])) == 15
    finally:
        evaluate.configure("main", "results")
