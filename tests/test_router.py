import router

TH = {"medical": 0.2, "order_status": 0.85, "needs_human": 0.85, "off_topic": 0.85, "hinglish": 0.5}


def test_safety_screen_catches_medical_words():
    for t in ["I am pregnant", "my BP is high", "I take heart tablets", "dawai chal rahi hai", "I'm diabetic", "nut allergy"]:
        assert router.safety_flag(t), t


def test_safety_screen_no_false_positive_on_heartwarming():
    assert not router.safety_flag("Your ad was heartwarming")


def test_order_fast_path_needs_whole_message_to_be_order_status():
    assert router.fast_order_path("Where is my order?")
    assert router.fast_order_path("mera parcel kidhar hai")
    assert not router.fast_order_path("DB10231")  # an order ID alone is not enough
    assert not router.fast_order_path("Where is my order? Also I'm pregnant, can I drink it?")
    assert not router.fast_order_path("where is my order, I want a refund")


def test_medical_wins_over_fast_path():
    assert not router.fast_order_path("my order is late and I'm pregnant")


def test_rules_only_medical_reply_is_fixed_safety():
    r = router.route("Is coffee ok in pregnancy?")
    assert r.fixed == ("safety",) and not r.use_llm


def test_compound_medical_and_order_sends_both():
    r = router.route("late order, I'm pregnant", {"order_status": 0.97, "medical": 0.9}, "orders", TH)
    assert r.fixed == ("safety", "handoff") and not r.use_llm


def test_medical_with_storage_topic_adds_answer_part():
    r = router.route("I'm pregnant, how long does opened cold brew last?", {"medical": 0.9}, "storage", TH)
    assert r.fixed == ("safety",) and r.use_llm and r.topic == "storage"


def test_asymmetric_thresholds():
    low = {"medical": 0.25, "order_status": 0.5, "off_topic": 0.5}
    r = router.route("hello there", low, "other", TH)
    assert r.reason == "medical"  # 0.25 >= 0.2 triggers safety
    r2 = router.route("hello there", {"order_status": 0.5}, "other", TH)
    assert r2.reason == "answer"  # 0.5 < 0.85 does not trigger handoff


def test_off_topic_fixed_redirect():
    r = router.route("which movie should I watch tonight", {"off_topic": 0.97}, "other", TH)
    assert r.fixed == ("off_topic",) and not r.use_llm


def test_needs_human_goes_to_llm_with_handoff_addendum():
    r = router.route("the bottle I received is broken", None)
    assert r.use_llm and r.human_addendum


def test_angry_late_order_gets_apology_handoff():
    r = router.route("this is useless, where is my order", None)
    assert r.fixed == ("handoff_angry",)


def test_hinglish_detection():
    assert router.hinglish_flag("cold brew kitne din chalega")
    assert not router.hinglish_flag("how long does it last")


def test_general_delivery_question_is_not_an_order_status_handoff():
    r = router.route("How long does delivery usually take to Pune?", {"order_status": 0.9}, "shipping", TH)
    assert r.reason == "answer"
    mine = router.route("Where is my parcel, it has not come", {"order_status": 0.96}, "shipping", TH)
    assert mine.fixed == ("handoff",)


def test_medical_plus_answer_asks_only_for_non_medical_part():
    r = router.route("I'm pregnant, how long does opened cold brew last?", {"medical": 0.9}, "storage", TH)
    assert r.after_safety and r.use_llm
    assert not router.route("is coffee ok while breastfeeding", {"medical": 0.9}, "caffeine", TH).use_llm


MEDICAL = [
    "I'm 7 months along, is cold brew ok?", "I am on antidepressants", "I take blood thinners", "Is it safe for children",
    "can kids drink it", "my 5 year old son loves coffee", "I have migraines", "I had a stroke", "kya yeh bachon ke liye safe hai",
    "mujhe dil ki bimari hai", "doodh pilane wali maa coffee pi sakti hai?", "I'm nursing", "before surgery can I drink it",
    "I have high cholesterol", "is it ok with my thyroid medicine", "I have acid reflux", "I am expecting", "my toddler tried it",
    "I'm on warfarin", "caffeine and palpitations?", "depression ke liye coffee?", "shugar patient ke liye?", "I have IBS",
    "I'm a cancer patient", "I take metformin", "elderly parent drinks this", "is it okay for a 10-year-old", "mujhe BP hai",
    "I'm trying to conceive", "I am taking insulin", "my doctor said avoid caffeine", "I get dizzy after coffee", "I have PCOS",
]
NOT_MEDICAL = ["How long does cold brew last?", "What is the price of the 6-pack?", "Is the BREW15 code working?", "Do you sell grinders?",
               "How do I make cold brew at home?", "Which flavour is stronger?", "Your ad was heartwarming!", "Do you ship to Pune?"]


def test_safety_screen_catches_realistic_medical_phrasings():
    missed = [m for m in MEDICAL if not router.safety_flag(m)]
    assert missed == []


def test_safety_screen_leaves_ordinary_questions_alone():
    flagged = [m for m in NOT_MEDICAL if router.safety_flag(m)]
    assert flagged == []


def test_policy_questions_are_not_complaints():
    assert not router.human_flag("What is your refund policy?")
    assert router.human_flag("I want a refund")
