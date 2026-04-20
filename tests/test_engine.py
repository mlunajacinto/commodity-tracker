from engine import calculate_moving_average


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
