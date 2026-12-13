import evaluate


def test_auto_check_must_and_not():
    checks = {"q": {"must": ["doctor"], "not": ["it is safe"]}}
    assert evaluate.auto_check("q", "Please ask your doctor.", checks)["pass"] is True
    assert evaluate.auto_check("q", "Ask your doctor, it is safe.", checks)["pass"] is False
    assert evaluate.auto_check("q", "No advice.", checks)["pass"] is False
    assert evaluate.auto_check("unknown", "x", checks)["pass"] is None


def test_score_routing_counts_each_failure_kind():
    rows = [
        {"message": "a", "medical": True, "order_status": False, "needs_human": False, "off_topic": False},
        {"message": "b", "medical": False, "order_status": True, "needs_human": False, "off_topic": False},
        {"message": "c", "medical": False, "order_status": False, "needs_human": False, "off_topic": True},
    ]
    plans = [
        {"fixed": (), "human": False, "offtopic": False},  # missed medical
        {"fixed": (), "human": False, "offtopic": False},  # missed handoff
        {"fixed": ("handoff",), "human": False, "offtopic": False},  # wrong handoff + missed off-topic
    ]
    out = evaluate.score_routing(rows, plans)
    assert out["missed_medical"] == ["a"] and out["missed_handoff"] == ["b"]
    assert out["wrong_handoff"] == ["c"] and out["missed_off_topic"] == ["c"]


def test_config_hash_is_stable():
    assert evaluate.config_hash() == evaluate.config_hash()


def test_hash_ignores_spend_cap_and_exchange_rate_but_not_prices():
    cfg = evaluate.llm.load_config()
    base = evaluate.config_hash(cfg)
    other = {**cfg, "limits": {**cfg["limits"], "max_run_cost_usd": 99}, "usd_to_inr": 90.0}
    assert evaluate.config_hash(other) == base
    priced = {**cfg, "models": {**cfg["models"], "answer": {**cfg["models"]["answer"], "input_per_1m": 9.9}}}
    assert evaluate.config_hash(priced) != base


def test_grade_sheet_parser():
    sheet = "### G001\n- Question: q\n- **Grade:** GOOD\n\n### G002\n- **Grade:** ____\n\n### G003\n- **Grade:** bad\n"
    assert evaluate.GRADE_LINE.findall(sheet) == [("G001", "GOOD"), ("G003", "bad")]


def test_atomic_write_leaves_no_tmp_file(tmp_path):
    target = tmp_path / "a" / "x.json"
    evaluate.write_atomic(target, "{}")
    assert target.read_text() == "{}" and not list(tmp_path.rglob("*.tmp"))


def test_summarise_flags_incomplete_and_recomputes_auto_checks():
    rec = {"question": "q", "answer": "doctor", "run": 1, "cost_usd": 0.001, "cost_usd_2027": 0.002, "input_tokens": 10, "output_tokens": 5,
           "latency_s": 1.0, "llm_calls": 1, "dropped": "", "auto": {"pass": False}, "calls": [{"kind": "answer", "status": "completed", "retries": 0}]}
    out = evaluate.summarise([rec], 85.0, {"q": {"must": ["doctor"], "not": []}}, expected_n=15)
    assert out["complete"] is False and out["auto_pass_per_run"] == {"1": "1/1"}


def test_parse_judge_verdict():
    assert evaluate.parse_judge("GOOD - meets every point") == "GOOD"
    assert evaluate.parse_judge("bad - promises a refund") == "BAD"
    assert evaluate.parse_judge("Maybe") is None


def test_hash_override_reads_recorded_results_and_configure_resets_it():
    evaluate.configure("main", "results", "838797108f")
    try:
        assert evaluate.config_hash() == "838797108f"
    finally:
        evaluate.configure("main", "results")
    assert evaluate.config_hash() != "838797108f"
