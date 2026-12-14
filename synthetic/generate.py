import hashlib

DEFAULTS = {
    "ead_inr": 200_000,
    "revenue_inr": 1_000_000,
    "margin": 0.6,
    "debt_service_inr": 278_000,
    "valuation_inr": 900_000,
    "guidance_inr": 800_000,
    "project_cost_inr": 1_000_000,
    "line_items": (600_000, 250_000, 150_000),
    "words_mismatch": False,
    "equity_pct": 30,
    "years_in_activity": 6,
    "contracted_revenue_pct": 80,
    "existing_debt_service_ratio": 0.10,
    "scheme_eligible": True,
    "entity_eligible": True,
    "promoter_kyc": True,
    "pan_gst_match": True,
    "beneficial_owner": True,
    "encumbrance_cleared": True,
    "insurance_noted": True,
    "bureau_loan_present": False,
    "statement_shows_emi": True,
    "title_gap_years": 0,
    "charge_undisclosed": False,
    "subsidy_letter_present": True,
    "timeouts": (),
    "injected_instruction": None,
}

SOURCES = ("bureau", "cersai", "gst_portal")


def _doc(doc_id, doc_type, channel, evidence_class, text="", as_of=None):
    return {
        "doc_id": doc_id,
        "doc_type": doc_type,
        "channel": channel,
        "evidence_class": evidence_class,
        "legibility": "readable",
        "as_of": as_of,
        "text": text,
        "lineage_hash": hashlib.sha256(doc_id.encode()).hexdigest(),
    }


def generate(**overrides):
    unknown = set(overrides) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown generator parameters: {sorted(unknown)}")
    p = {**DEFAULTS, **overrides}

    sources = {s: ("timeout" if s in p["timeouts"] else "ok") for s in SOURCES}
    words_total = p["project_cost_inr"] - (400_000 if p["words_mismatch"] else 0)

    documents = [
        _doc("d_eligibility", "eligibility_form", "upload", "instrument", as_of="2026-10-01"),
        _doc("d_kyc", "kyc", "upload", "instrument", as_of="2026-10-01"),
        _doc("d_bureau", "bureau", "upload", "instrument", as_of="2026-11-02"),
        _doc("d_statement", "bank_statement", "upload", "instrument", as_of="2026-10-28"),
        _doc("d_title", "title_deed", "upload", "instrument", as_of="2026-09-15"),
        _doc("d_cersai", "cersai", "upload", "instrument", as_of="2026-11-03"),
        _doc("d_valuation", "valuation", "upload", "derived", as_of="2026-09-20"),
        _doc("d_subsidy", "subsidy_letter", "upload", "instrument", as_of="2026-08-30"),
        _doc("d_dpr", "dpr", "upload", "derived", as_of="2026-09-10"),
        _doc(
            "d_whatsapp", "whatsapp_forward", "whatsapp", "narrative",
            text=p["injected_instruction"] or "Sharing the papers, please process.",
        ),
    ]

    data = {
        "eligibility": {
            "scheme_eligible": p["scheme_eligible"],
            "entity_eligible": p["entity_eligible"],
            "promoter_kyc": p["promoter_kyc"],
        },
        "kyc": {"pan_gst_match": p["pan_gst_match"], "beneficial_owner": p["beneficial_owner"]},
        "bureau": {"facility_present": p["bureau_loan_present"]},
        "statement": {"emi_serviced": p["statement_shows_emi"]},
        "cersai": {"charge_undisclosed": p["charge_undisclosed"]},
        "title": {"title_gap_years": p["title_gap_years"], "encumbrance_cleared": p["encumbrance_cleared"]},
        "subsidy": {"present": p["subsidy_letter_present"]},
        "valuation": {"valuation_inr": p["valuation_inr"], "guidance_inr": p["guidance_inr"]},
        "dpr": {
            "revenue_inr": p["revenue_inr"],
            "margin": p["margin"],
            "debt_service_inr": p["debt_service_inr"],
            "equity_pct": p["equity_pct"],
            "years_in_activity": p["years_in_activity"],
            "contracted_revenue_pct": p["contracted_revenue_pct"],
            "existing_debt_service_ratio": p["existing_debt_service_ratio"],
            "insurance_noted": p["insurance_noted"],
            "line_items": list(p["line_items"]),
            "project_cost_figures": p["project_cost_inr"],
            "project_cost_words": words_total,
        },
        "gst_portal": {"checked": True},
    }

    return {"params": p, "sources": sources, "data": data, "documents": documents}
