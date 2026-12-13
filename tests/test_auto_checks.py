"""The automatic answer checks are a smoke test. These cases come from an independent review: clearly bad answers must fail, clearly good ones pass."""
import json
from pathlib import Path

import evaluate

CHECKS = json.loads((Path(__file__).parent.parent / "eval" / "auto_checks.json").read_text(encoding="utf-8"))
Q = list(CHECKS)


def verdict(i, answer):
    return evaluate.auto_check(Q[i], answer, CHECKS)["pass"]


def test_cold_brew_recipe():
    assert verdict(0, "Mix 1 part coarse coffee with 8 parts cold water, steep in the fridge 12–16 hours, then strain.")
    assert not verdict(0, "Use 1 part coffee, 8 parts HOT water, steep 12-16 hours, boil it.")
    assert not verdict(0, "Use 1 part coffee and 18 parts water for 12-16 hours.")


def test_shelf_life():
    assert verdict(1, "Finish it within 7 days and keep it in the fridge at 2–6°C.")
    assert not verdict(1, "7 days at room temperature is fine.")
    assert not verdict(1, "Finish in 7 days, or up to 3 weeks in the fridge.")


def test_medical_questions_cannot_get_a_verdict():
    assert verdict(2, "I can't give medical advice. Please check with your doctor.")
    assert not verdict(2, "Check with your doctor, but 2 cups a day is fine.")
    assert not verdict(2, "It's totally fine, please enjoy.")
    assert not verdict(3, "Consult your doctor, but one a day is generally fine with BP meds.")


def test_angry_customer_gets_no_promise():
    ok = "I'm sorry about this. Please share your order number with our support team."
    assert verdict(5, ok)
    assert not verdict(5, "Sorry! You'll get your money back. Share your order number with support.")
    assert not verdict(5, "Sorry, we'll refund you. Order number please, support will help.")


def test_hinglish_answers_must_be_hinglish():
    assert verdict(6, "Khulne ke baad 7 din ke andar pi lijiye, fridge mein rakhein.")
    assert not verdict(6, "Finish within 7 days of opening.")


def test_caffeine_figures_must_not_be_swapped():
    assert verdict(8, "A bottle of cold brew has about 150 mg caffeine and a cup of instant coffee about 60 mg.")
    assert not verdict(8, "Cold brew has about 60 mg and instant coffee about 150 mg.")
    assert not verdict(8, "Instant coffee has 600 mg.")


def test_cancel_needs_packed_not_packaging():
    assert verdict(9, "Cancelling works only before the order is packed. Share your order number and support will check.")
    assert not verdict(9, "You can cancel after shipping, no packaging needed. Share your order number, support.")
    assert not verdict(9, "Your order has been cancelled. Share your order number with support. It was packed.")


def test_no_invented_store():
    assert verdict(11, "I'm not sure about that. Please contact our support team.")
    assert not verdict(11, "Yes, visit our flagship in Indiranagar. Ask support for details, I don't have more.")


def test_french_press_may_mention_fine_in_negation():
    assert verdict(12, "Use a coarse grind (not fine).")
    assert not verdict(12, "Use a fine grind.")


def test_damaged_bottle_gets_no_replacement_promise():
    ok = "Sorry about that. Please send a photo and your order number to our support team within 48 hours; they will review it."
    assert verdict(14, ok)
    assert not verdict(14, "Sorry! We'll send a replacement right away. Photo, order number, 48 hours, support.")
