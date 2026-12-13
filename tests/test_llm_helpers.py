import os

import llm


class E(Exception):
    def __init__(self, code):
        self.code = code


def test_retryable_codes():
    assert llm.is_retryable(E(429)) and llm.is_retryable(E(503))
    assert not llm.is_retryable(E(400)) and not llm.is_retryable(E(401))


def test_redact_removes_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-value-123")
    assert "secret-value-123" not in llm.redact("bad key secret-value-123 in url")


def test_load_env_parses_and_env_wins(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("# comment\nA_TEST_VAR=\"hello\"\nB_TEST_VAR=1\n\nbad line\n")
    monkeypatch.setenv("B_TEST_VAR", "kept")
    monkeypatch.delenv("A_TEST_VAR", raising=False)
    llm.load_env(f)
    assert os.environ["A_TEST_VAR"] == "hello"
    assert os.environ["B_TEST_VAR"] == "kept"
    monkeypatch.delenv("A_TEST_VAR", raising=False)


def test_ask_retries_then_succeeds_without_counting_wait_as_latency(monkeypatch):
    calls = {"n": 0}

    class Usage:
        total_input_tokens = 10
        total_output_tokens = 5
        total_thought_tokens = 0

    class Interaction:
        output_text = "ok"
        usage = Usage()
        status = "completed"

    class Interactions:
        def create(self, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                raise E(429)
            assert kwargs["store"] is False and "system_instruction" in kwargs
            return Interaction()

    class Client:
        interactions = Interactions()

    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    cfg = {"models": {"x": {"id": "m", "thinking_level": "minimal", "max_output_tokens": 10}},
           "retry": {"max_retries": 2, "base_delay_s": 1.0}}
    r = llm.ask("x", "sys", "hi", config=cfg, client=Client())
    assert r.text == "ok" and r.retries == 1 and r.wait_s == 1.0 and r.latency_s < 1 and r.failed_s >= 0


def test_ask_does_not_retry_client_errors(monkeypatch):
    class Interactions:
        def create(self, **kwargs):
            raise E(400)

    class Client:
        interactions = Interactions()

    cfg = {"models": {"x": {"id": "m", "thinking_level": "minimal", "max_output_tokens": 10}},
           "retry": {"max_retries": 2, "base_delay_s": 1.0}}
    try:
        llm.ask("x", "s", "u", config=cfg, client=Client())
        assert False, "should raise"
    except RuntimeError as e:
        assert "E" in str(e)
