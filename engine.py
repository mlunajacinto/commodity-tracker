def calculate_moving_average(
    prices: list[tuple[str, float]], window: int
) -> float | None:
    if len(prices) < window:
        return None
    recent = [price for _, price in prices[-window:]]
    return sum(recent) / window
