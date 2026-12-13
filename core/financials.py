from core.halt import exact


def expected_loss(pd, lgd, ead):
    return exact(pd) * exact(lgd) * exact(ead)


def gross_interest(a):
    return exact(a["ead_inr"]) * exact(a["coupon"]) * exact(a["avg_outstanding_fraction"])


def opex(a):
    return exact(a["ead_inr"]) * exact(a["opex_fraction_of_ead"])


def price_covers_el(el, a):
    return el + opex(a) <= gross_interest(a)


def dscr_stressed(revenue, margin, debt_service, a):
    if None in (revenue, margin, debt_service) or debt_service == 0:
        return None
    stressed_cash = (
        exact(revenue) * exact(a["stress_yield"]) * exact(a["stress_price"])
        * exact(margin) / exact(a["stress_opex"])
    )
    return stressed_cash / exact(debt_service)


def cover_ratio(valuation, guidance, a):
    if valuation is None or guidance is None:
        return None
    haircut = 1 - exact(a["haircut_forced_sale"]) - exact(a["haircut_time_to_recover"]) - exact(a["haircut_legal_costs"])
    return min(exact(valuation), exact(guidance)) * haircut / exact(a["ead_inr"])


def lgd_from_cover(cover, a):
    if cover is None:
        return None
    for row in a["lgd_by_cover"]:
        if cover >= exact(row["min_cover"]):
            return exact(row["lgd"])
    return None


def _higher_better(value, thresholds):
    if value is None:
        return None
    for limit, points in thresholds:
        if value >= limit:
            return points
    return 1


def _lower_better(value, thresholds):
    if value is None:
        return None
    for limit, points in thresholds:
        if value <= limit:
            return points
    return 1


def scorecard(inputs):
    """Six monotonic variables, 1/3/5 points each. Any missing input makes the
    whole score None (unknown), never a low band. Breakpoints are integer bands;
    gaps between bands resolve to the lower score."""
    parts = {
        "cover_ratio": _higher_better(inputs.get("cover_ratio"), [(exact("2.0"), 5), (exact("1.5"), 3)]),
        "equity_pct": _higher_better(inputs.get("equity_pct"), [(exact(30), 5), (exact(20), 3)]),
        "years_in_activity": _higher_better(inputs.get("years_in_activity"), [(5, 5), (2, 3)]),
        "contracted_revenue_pct": _higher_better(inputs.get("contracted_revenue_pct"), [(exact(70), 5), (exact(40), 3)]),
        "existing_debt_service_ratio": _lower_better(inputs.get("existing_debt_service_ratio"), [(exact("0.15"), 5), (exact("0.40"), 3)]),
        "dscr_stressed": _higher_better(inputs.get("dscr_stressed"), [(exact("1.75"), 5), (exact("1.25"), 3)]),
    }
    if any(v is None for v in parts.values()):
        return None, parts
    return sum(parts.values()), parts


def band_from_score(score):
    if score is None:
        return None
    if score >= 26:
        return "A"
    if score >= 21:
        return "B"
    if score >= 16:
        return "C"
    if score >= 11:
        return "D"
    return "E"
