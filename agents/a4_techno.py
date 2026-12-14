from core.types import make_claim

DPR_FIELDS = (
    "revenue_inr",
    "margin",
    "debt_service_inr",
    "equity_pct",
    "years_in_activity",
    "contracted_revenue_pct",
    "existing_debt_service_ratio",
)


def run(case):
    dpr = case["data"]["dpr"]
    claims = [make_claim("A4", f, dpr[f], "d_dpr", "derived") for f in DPR_FIELDS]
    claims.append(make_claim("A4", "insurance_noted", dpr["insurance_noted"], "d_dpr", "instrument"))

    recompute_ok = sum(dpr["line_items"]) == dpr["project_cost_figures"] == dpr["project_cost_words"]
    claims.append(
        make_claim(
            "A4", "project_cost_inr", dpr["project_cost_figures"], "d_dpr", "derived",
            recompute_failed=not recompute_ok,
        )
    )
    return claims, []
