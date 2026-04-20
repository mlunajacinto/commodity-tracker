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


def calculate_contract_delta(current_price: float, escalated_price: float) -> float:
    if escalated_price == 0:
        return 0.0
    return ((current_price - escalated_price) / escalated_price) * 100


def get_recommendation(delta_pct: float) -> str:
    if delta_pct <= -3.0:
        return "BUY"
    elif delta_pct <= 3.0:
        return "HOLD"
    elif delta_pct <= 8.0:
        return "WATCH"
    else:
        return "RENEGOTIATE"
