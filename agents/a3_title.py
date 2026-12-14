from core.sources import fetch
from core.types import make_claim


def run(case):
    cersai, r_cersai = fetch(case, "cersai", "cersai", "cersai_search")
    title = case["data"]["title"]
    subsidy = case["data"]["subsidy"]
    valuation = case["data"]["valuation"]

    claims = [
        make_claim(
            "A3", "charge_undisclosed",
            None if cersai is None else cersai["charge_undisclosed"],
            "d_cersai", "instrument",
        ),
        make_claim("A3", "title_gap_years", title["title_gap_years"], "d_title", "instrument"),
        make_claim("A3", "encumbrance_cleared", title["encumbrance_cleared"], "d_title", "instrument"),
        make_claim("A3", "subsidy_letter_present", subsidy["present"], "d_subsidy", "instrument"),
        make_claim("A3", "valuation_inr", valuation["valuation_inr"], "d_valuation", "derived"),
        make_claim("A3", "guidance_inr", valuation["guidance_inr"], "d_valuation", "derived"),
    ]
    return claims, [r_cersai]
