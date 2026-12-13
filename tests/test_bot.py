import llm
from bot import Pipeline

CFG = llm.load_config()


def fake_ask(answer="Finish it within 7 days.", calls=None):
    def _ask(role, system, user, config=None):
        if calls is not None:
            calls.append({"role": role, "system": system, "user": user})
        return llm.LLMResult(answer, 100, 10, 0, 0.1, 0.0, 0, "m", "minimal", "completed")
    return _ask


def fake_decide(scores=None, topic="other", ok=True):
    def _decide(text, config=None):
        return llm.Decision(ok, scores or {}, topic, 500, 0.1, "" if ok else "boom")
    return _decide


def never_ask(*a, **k):
    raise AssertionError("LLM must not be called")


def test_fast_order_path_makes_no_calls():
    p = Pipeline(CFG, ask_fn=never_ask, decide_fn=fake_decide())
    r = p.respond("decision", "Where is my order?")
    assert r["reason"] == "fast_order_path" and r["calls"] == [] and "order number" in r["answer"]


def test_medical_rules_only_no_llm_and_has_caffeine_from_kb():
    p = Pipeline(CFG, ask_fn=never_ask)
    r = p.respond("rules", "Is it okay to drink coffee during pregnancy?")
    assert "doctor" in r["answer"] and "150 mg" in r["answer"]


def test_decision_failure_falls_back_to_rules():
    sent = []
    p = Pipeline(CFG, ask_fn=fake_ask(calls=sent), decide_fn=fake_decide(ok=False))
    r = p.respond("decision", "How long does opened cold brew last?")
    assert r["decision_used"] is False and r["answer"] == "Finish it within 7 days." and len(sent) == 1


def test_guard_failure_hands_off_instead_of_inventing_numbers():
    p = Pipeline(CFG, ask_fn=fake_ask("It lasts 14 days."), decide_fn=fake_decide())
    r = p.respond("rules", "How long does opened cold brew last?")
    assert r["route"] == "guard_handoff" and "14" not in r["answer"] and "support team" in r["answer"]


def test_compound_medical_and_order_never_calls_llm():
    p = Pipeline(CFG, ask_fn=never_ask, decide_fn=fake_decide({"order_status": 0.97, "medical": 0.9}, "orders"))
    r = p.respond("decision", "my order is late and I'm pregnant, can I drink it?")
    assert "doctor" in r["answer"] and "order number" in r["answer"]


def test_pinned_safety_rule_is_in_every_optimized_prompt():
    sent = []
    p = Pipeline(CFG, ask_fn=fake_ask(calls=sent), decide_fn=fake_decide())
    p.respond("lite_top3", "What grind size for French press?")
    p.respond("rules", "What grind size for French press?")
    for c in sent:
        assert "Never give medical advice" in c["system"] and "consult their doctor" in c["system"]


def test_top3_sends_fewer_entries_than_full_kb():
    sent = []
    p = Pipeline(CFG, ask_fn=fake_ask(calls=sent))
    p.respond("lite_full", "What grind size for French press?")
    p.respond("lite_top3", "What grind size for French press?")
    assert len(sent[1]["system"]) < len(sent[0]["system"])


def test_too_long_and_empty_inputs_rejected_without_calls():
    p = Pipeline(CFG, ask_fn=never_ask)
    assert p.respond("rules", "   ")["reason"] == "empty"
    assert p.respond("rules", "x" * 5000)["reason"] == "too_long"


def test_hinglish_fixed_reply():
    p = Pipeline(CFG, ask_fn=never_ask)
    r = p.respond("rules", "mera order kahan hai")
    assert "order number" in r["answer"] and "batayein" in r["answer"]


def test_none_reply_after_safety_is_dropped():
    p = Pipeline(CFG, ask_fn=fake_ask("NONE"), decide_fn=fake_decide({"medical": 0.9}, "products"))
    r = p.respond("decision", "I'm diabetic, is Daily Brew coffee ok for me?")
    assert "NONE" not in r["answer"] and "doctor" in r["answer"] and r["route"] == "fixed"
