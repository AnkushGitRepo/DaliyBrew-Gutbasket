import costing

FLASH = {"input_per_1m": 0.75, "output_per_1m": 3.75,
         "from_2027_01_01": {"input_per_1m": 1.5, "output_per_1m": 7.5}}


def test_cost_includes_thinking_tokens_at_output_rate():
    # 1000 in, 200 out, 300 thought -> 1000*0.75 + 500*3.75 = 2625 -> 0.002625 USD
    assert abs(costing.cost_usd(1000, 200, 300, FLASH) - 0.002625) < 1e-12


def test_2027_prices_double():
    now = costing.cost_usd(1000, 200, 300, FLASH)
    later = costing.cost_usd(1000, 200, 300, FLASH, from_2027=True)
    assert abs(later - 2 * now) < 1e-12


def test_decision_model_has_no_output_cost():
    router = {"input_per_1m": 0.10, "output_per_1m": 0.0}
    assert abs(costing.decision_cost_usd(2000, router) - 0.0002) < 1e-12


def test_inr_per_1000():
    assert abs(costing.inr_per_1000(0.002, 85.0) - 170.0) < 1e-9


def test_median():
    assert costing.median([3, 1, 2]) == 2
    assert costing.median([1, 2, 3, 4]) == 2.5
    assert costing.median([]) is None
