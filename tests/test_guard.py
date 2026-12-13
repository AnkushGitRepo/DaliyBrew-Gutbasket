from guard import check_answer, quantities

KB1 = "Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish within 7 days. Store coffee beans in an airtight container; use within 4 weeks of opening."


def ok(answer, ctx=KB1, user=""):
    return check_answer(answer, ctx, user).ok


def test_matching_number_and_unit_passes():
    assert ok("Finish it within 7 days of opening.")


def test_same_number_wrong_unit_fails():
    assert not ok("It lasts 7 weeks.")
    assert not ok("Finish within 4 days.")


def test_invented_number_fails():
    assert not ok("It stays fresh for 14 days.")
    assert not ok("It costs ₹499.", "Cold brew 6-pack costs ₹540.")


def test_range_covers_both_ends_only():
    assert ok("Keep it at 2°C to 6°C.") and ok("Keep it at 2–6°C.")
    assert not ok("Keep it at 4°C.")


def test_hinglish_units_map():
    assert ok("Khulne ke baad 7 din ke andar pi lijiye.")
    assert not ok("7 ghante ke andar pi lijiye.")


def test_user_typed_numbers_are_exempt():
    assert ok("Sorry about the wait on your 9 day old order.", KB1, "my order is 9 day old")
    assert not ok("Sorry about the wait on your 9 day old order.")


def test_small_numbers_are_not_allowlisted():
    assert not ok("You will get 2 free bottles.")


def test_number_words_with_units_are_read():
    assert ok("Finish within seven days.")
    assert not ok("Finish within ten days.")


def test_order_ids_and_ids_are_ignored():
    assert ok("Please share your order number, like DB10231.")


def test_rupee_prefix_and_word_forms():
    ctx = "Classic 6-pack costs ₹540 (MRP ₹600)."
    assert ok("It costs Rs 540.", ctx) and ok("It costs 540 rupees.", ctx)
    assert quantities("₹540")[0] == (540.0, "rupee")


def test_business_days_range():
    ctx = "Delivery takes 3–7 business days."
    assert ok("Delivery takes 3 to 7 business days.", ctx)
    assert not ok("Delivery takes 5 business days.", ctx)


def test_attached_and_spaced_units_are_checked():
    assert not ok("It has 250g of caffeine.", "One cup has about 250 mg caffeine.")
    assert ok("It has 250mg of caffeine.", "One cup has about 250 mg caffeine.")
    assert not ok("Take 60 % off.", "within 60 days")
    assert ok("Take 15 % off.", "15% off with code")


def test_foreign_currency_and_fahrenheit_never_match():
    assert not ok("It costs $540.", "costs ₹540")
    assert not ok("It costs 540 USD.", "costs ₹540")
    assert not ok("Keep it at 2-6 °F.", KB1)


def test_em_dash_ranges_cover_both_ends():
    assert ok("Delivery takes 3—7 business days.", "Delivery takes 3–7 business days.")
    assert not ok("Delivery takes 4—7 business days.", "Delivery takes 3–7 business days.")


def test_time_of_day_is_not_parsed_as_minutes():
    ctx = "Available 10 am to 7 pm IST."
    assert ok("We are open 10:00 AM to 7:00 PM IST.", ctx)


def test_bottles_match_a_six_pack():
    assert ok("The 6-pack has 6 bottles.", "sold as a 6-pack for ₹540")


def test_thousands_comma_only_merges_real_thousands():
    assert ok("It costs ₹1,000.", "price ₹1000")


def test_promise_hits_catches_numberless_promises():
    from guard import promise_hits
    for bad in ("We will refund you right away.", "Your order has been packed.", "It will arrive tomorrow.", "A free bottle is on us.",
                "Refund processed? A replacement will be sent."):
        assert promise_hits(bad), bad
    assert not promise_hits("Our support team can look into your refund request.")
    assert promise_hits("Yes, it is safe for you.", health_context=True)
    assert not promise_hits("Yes, it is safe to store at 2–6°C.", health_context=False)
