import baseline
import llm


class Answer:
    def __init__(self, noul=None, choice=None):
        self.noul, self.choice = noul, choice


class Result:
    def __init__(self, scores, topic, tokens=500):
        self.answers = {name: Answer(noul=v) for name, v in scores.items()}
        self.answers["topic"] = Answer(choice=topic)
        self.usage = type("U", (), {"total_input_tokens": tokens})()


class Client:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []
        self.decisions = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.result


SCORES = {name: 0.1 for name in llm.YES_NO_QUESTIONS}


def test_decide_parses_signals_topic_and_tokens():
    client = Client(Result({**SCORES, "medical": 0.93}, "storage", 512))
    d = llm.decide("hello", client=client)
    assert d.ok and d.scores["medical"] == 0.93 and d.topic == "storage" and d.input_tokens == 512
    sent = client.calls[0]
    assert sent["model"] == "gemini-decision-1" and set(sent["questions"]) == set(llm.YES_NO_QUESTIONS) | {"topic"}
    assert sent["questions"]["topic"]["type"] == "choice" and "other" in sent["questions"]["topic"]["criteria"]


def test_decide_never_raises_and_reports_the_error_without_the_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-abc-123")
    d = llm.decide("hello", client=Client(error=TimeoutError("timed out calling with secret-abc-123")))
    assert not d.ok and d.scores == {} and "secret-abc-123" not in d.error and "TimeoutError" in d.error


def test_decide_without_a_key_falls_back_instead_of_crashing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "load_env", lambda *a, **k: None)
    d = llm.decide("hello")
    assert not d.ok and "GEMINI_API_KEY" in d.error


def test_starter_call_llm_returns_billed_output_including_thinking(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda role, system, user, *a, **k: llm.LLMResult("hi", 111, 20, 80, 0.1, 0.0, 0.0, 0, "m", "medium", "completed"))
    assert baseline.call_llm("sys", "q") == ("hi", 111, 100)


def test_make_client_requires_a_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "load_env", lambda *a, **k: None)
    try:
        llm.make_client()
        assert False
    except RuntimeError as e:
        assert "GEMINI_API_KEY" in str(e)
