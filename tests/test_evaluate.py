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
