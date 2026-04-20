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


def _get_rationale(
    delta_pct: float | None,
    recommendation: str | None,
    current_price: float | None,
    escalated_price: float | None,
) -> str:
    if recommendation is None or escalated_price is None or current_price is None:
        return "No contract baseline set — add one to enable delta analysis"
    diff = abs(current_price - escalated_price)
    direction = "above" if current_price > escalated_price else "below"
    if recommendation == "BUY":
        return f"Market ${diff:.0f}/mt {direction} contract escalation — opportunistic buy window"
    elif recommendation == "HOLD":
        return "Market within ±3% of contract escalation — no action needed"
    elif recommendation == "WATCH":
        return f"Market {abs(delta_pct):.1f}% above contract escalation — monitor trajectory"
    else:
        return f"Market {abs(delta_pct):.1f}% above contract escalation — escalation clause review warranted"


def generate_brief(
    metal: str,
    prices: list[tuple[str, float]],
    contract: dict | None,
    ppi_series: list[tuple[str, float]],
) -> dict:
    """
    prices:     [(date_str, price), ...] oldest-first
    contract:   {'baseline_price': float, 'baseline_date': str} or None
    ppi_series: [(date_str, ppi_value), ...] oldest-first
    """
    current_price = prices[-1][1] if prices else None
    last_updated = prices[-1][0] if prices else None

    ma4 = calculate_moving_average(prices, 4)
    ma12 = calculate_moving_average(prices, 12)

    escalated_price = None
    delta_pct = None
    recommendation = None

    if contract and ppi_series and current_price is not None:
        baseline_date = contract["baseline_date"]
        ppi_at_baseline = None
        for date_str, val in ppi_series:
            if date_str <= baseline_date:
                ppi_at_baseline = val
        ppi_current = ppi_series[-1][1] if ppi_series else None

        if ppi_at_baseline is not None and ppi_current is not None:
            escalated_price = calculate_escalated_price(
                contract["baseline_price"], ppi_at_baseline, ppi_current
            )
            delta_pct = calculate_contract_delta(current_price, escalated_price)
            recommendation = get_recommendation(delta_pct)

    return {
        "metal": metal,
        "current_price": current_price,
        "ma4": ma4,
        "ma12": ma12,
        "escalated_price": escalated_price,
        "delta_pct": delta_pct,
        "recommendation": recommendation,
        "rationale": _get_rationale(delta_pct, recommendation, current_price, escalated_price),
        "last_updated": last_updated,
    }
