import llm
import replies
from bot import Pipeline
import bot

CFG = llm.load_config()
KB005 = "One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. One cup of our instant coffee has about 60 mg."
KB017 = "The Daily Brew support team is available Monday to Saturday, 10 am to 7 pm IST, on WhatsApp and email. Outside these hours, leave a message and the team will reply the next working day."
ENGLISH_KB_SENTENCES = ("One 200 ml bottle", "instant coffee has about", "Monday to Saturday", "leave a message and the team")


def pipeline(**kw):
    return Pipeline(CFG, client_factory=lambda **k: None, **kw) if False else bot.Pipeline(CFG, client_factory=lambda **k: None, **kw)


def never_ask(*a, **k):
    raise AssertionError("LLM must not be called")


def test_hinglish_facts_take_their_numbers_from_the_kb_text():
    facts = replies.hinglish_facts(KB005, KB017)
    assert "150 mg" in facts["caffeine"] and "60 mg" in facts["caffeine"] and "200 ml" in facts["caffeine"]
    assert "10 baje" in facts["support"] and "7 baje" in facts["support"] and "Monday se Saturday" in facts["support"]
    for sentence in ENGLISH_KB_SENTENCES:
        assert sentence not in facts["caffeine"] + facts["support"]


def test_changing_the_kb_changes_the_hinglish_reply_so_no_number_is_typed_in_the_template():
    changed = replies.hinglish_facts(KB005.replace("150", "175"), KB017.replace("10 am", "9 am"))
    assert "175 mg" in changed["caffeine"] and "9 baje" in changed["support"]


def test_unexpected_kb_shape_falls_back_to_the_english_sentence_instead_of_guessing():
    facts = replies.hinglish_facts("Caffeine info changed.", "Support is open all week.")
    assert facts == {"caffeine": "Caffeine info changed.", "support": "Support is open all week."}


def test_hinglish_safety_and_handoff_replies_contain_no_english_kb_sentence():
    p = pipeline(ask_fn=never_ask)
    for text in ("Kya yeh coffee pregnancy mein pi sakte hain?", "mera order kahan hai"):
        answer = p.respond("rules", text)["answer"]
        assert not any(s in answer for s in ENGLISH_KB_SENTENCES), answer
    assert "150 mg" in p.respond("rules", "Kya yeh coffee pregnancy mein pi sakte hain?")["answer"]


def test_english_replies_still_use_the_english_kb_sentences():
    p = pipeline(ask_fn=never_ask)
    assert "One 200 ml bottle" in p.respond("rules", "Is coffee ok in pregnancy?")["answer"]
    assert "Monday to Saturday" in p.respond("rules", "Where is my order?")["answer"]


def test_the_ablation_keeps_the_old_english_facts_in_hinglish_replies():
    p = pipeline(ask_fn=never_ask)
    answer = p.respond("decision_en_facts", "Kya yeh coffee pregnancy mein pi sakte hain?")["answer"]
    assert "One 200 ml bottle" in answer


def fake_ask_capture(sent):
    def _ask(role, system, user, config=None, client=None):
        sent.append(system)
        return llm.LLMResult("Finish it within 7 days.", 100, 10, 0, 0.1, 0.0, 0.0, 0, "m", "minimal", "completed")
    return _ask


def test_language_nudge_is_sent_only_for_hinglish_customers_and_not_in_the_ablation():
    sent = []
    p = pipeline(ask_fn=fake_ask_capture(sent))
    p.respond("rules", "Cold brew kitne din chalega khulne ke baad?")
    p.respond("rules", "How long does opened cold brew last?")
    p.respond("decision_en_facts", "Cold brew kitne din chalega khulne ke baad?")
    assert "Reply fully in Hinglish" in sent[0]
    assert "Reply fully in Hinglish" not in sent[1] and "Reply fully in Hinglish" not in sent[2]
