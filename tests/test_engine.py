from engine import (
    calculate_moving_average,
    calculate_escalated_price,
    calculate_contract_delta,
    get_recommendation,
)


def test_ma_4week_correct():
    prices = [
        ("2026-01-05", 100.0),
        ("2026-01-12", 110.0),
        ("2026-01-19", 90.0),
        ("2026-01-26", 100.0),
    ]
    assert calculate_moving_average(prices, 4) == 100.0


def test_ma_12week_correct():
    # values 10, 20, ..., 120 → mean = 65.0
    prices = [(f"2026-01-{i:02d}", float(i * 10)) for i in range(1, 13)]
    assert calculate_moving_average(prices, 12) == 65.0


def test_ma_insufficient_data_returns_none():
    prices = [("2026-01-05", 100.0), ("2026-01-12", 110.0)]
    assert calculate_moving_average(prices, 4) is None


def test_escalated_price_6month_increase():
    # PPI rose 10%: 100.0 → 110.0 — baseline scales up proportionally
    result = calculate_escalated_price(2000.0, 100.0, 110.0)
    assert abs(result - 2200.0) < 0.01


def test_escalated_price_same_ppi():
    # PPI unchanged — escalated price equals baseline
    result = calculate_escalated_price(2000.0, 110.0, 110.0)
    assert result == 2000.0


def test_escalated_price_decrease():
    # PPI fell 5%: 100.0 → 95.0 — baseline scales down
    result = calculate_escalated_price(2000.0, 100.0, 95.0)
    assert abs(result - 1900.0) < 0.01


def test_delta_positive():
    # Current 10% above escalated
    delta = calculate_contract_delta(1100.0, 1000.0)
    assert abs(delta - 10.0) < 0.001


def test_delta_negative():
    # Current 5% below escalated
    delta = calculate_contract_delta(950.0, 1000.0)
    assert abs(delta - (-5.0)) < 0.001


def test_recommendation_buy():
    assert get_recommendation(-5.0) == "BUY"


def test_recommendation_hold_at_zero():
    assert get_recommendation(0.0) == "HOLD"


def test_recommendation_hold_at_upper_boundary():
    # 3.0 is the inclusive upper bound of HOLD
    assert get_recommendation(3.0) == "HOLD"


def test_recommendation_watch():
    assert get_recommendation(5.5) == "WATCH"


def test_recommendation_renegotiate():
    assert get_recommendation(8.1) == "RENEGOTIATE"


def test_delta_escalated_price_zero():
    assert calculate_contract_delta(1000.0, 0.0) == 0.0
