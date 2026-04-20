def calculate_moving_average(
    prices: list[tuple[str, float]], window: int
) -> float | None:
    if len(prices) < window:
        return None
    recent = [price for _, price in prices[-window:]]
    return sum(recent) / window


def calculate_escalated_price(
    baseline_price: float,
    ppi_at_baseline: float,
    ppi_current: float,
) -> float:
    if ppi_at_baseline == 0:
        return baseline_price
    return baseline_price * (ppi_current / ppi_at_baseline)
