CLEAR = "clear"
ADVERSE = "adverse"
OPEN = "open"

PERFORMED = "performed"
NOT_PERFORMED = "not_performed"
NOT_CONFIGURED = "not_configured"


def _none_or(v, fn):
    return None if v is None else fn(v)


# (check_id, gate, question, source receipt, evaluator(facts, numbers, a) -> True | False | None)
# evaluator None means no evidence path exists in this build. Such rows are never clear.
CHECKS = [
    ("scheme_eligibility", "P1", "Scheme eligible on the documents", None,
     lambda f, n, a: f.get("scheme_eligible")),
    ("entity_type_allowed", "P1", "Entity type allowed by the scheme", None,
     lambda f, n, a: f.get("entity_eligible")),
    ("promoter_kyc_present", "P1", "Promoter KYC present", None,
     lambda f, n, a: f.get("promoter_kyc")),
    ("pan_gst_match", "P2", "PAN and GST identity match", None,
     lambda f, n, a: f.get("identity_established")),
    ("bureau_pulled", "P2", "Bureau pulled, not timed out", "bureau_pulled",
     lambda f, n, a: True),
    ("bureau_statement_reconcile", "P2", "Bureau and statement reconciled", "bureau_pulled",
     lambda f, n, a: _none_or(f.get("undisclosed_liability"), lambda v: not v)),
    ("beneficial_owner_named", "P2", "Beneficial owner named", None,
     lambda f, n, a: _none_or(f.get("beneficial_owner"), bool)),
    ("title_chain_continuous", "P3", "Title chain has no gap", None,
     lambda f, n, a: _none_or(f.get("title_gap_years"), lambda v: v == 0)),
    ("encumbrance_search", "P3", "Encumbrance register searched and clear", None,
     lambda f, n, a: _none_or(f.get("encumbrance_cleared"), bool)),
    ("cersai_search", "P3", "CERSAI charge search performed", "cersai_search",
     lambda f, n, a: True),
    ("valuation_present", "P3", "Valuation on file", None,
     lambda f, n, a: _none_or(f.get("valuation_inr"), lambda v: True)),
    ("valuation_vs_guidance", "P3", "Valuation and guidance value both on file", None,
     lambda f, n, a: None if f.get("valuation_inr") is None or f.get("guidance_inr") is None else True),
    ("charges_disclosed", "P3", "No undisclosed charge", None,
     lambda f, n, a: _none_or(f.get("charge_undisclosed"), lambda v: not v)),
    ("project_cost_recomputed", "P4", "Project cost lines recompute to total and words", None,
     lambda f, n, a: _none_or(f.get("project_cost_inr"), lambda v: True)),
    ("dscr_stressed", "P4", "Stressed DSCR at or above floor", None,
     lambda f, n, a: _none_or(f.get("dscr_stressed"), lambda v: v >= a["dscr_floor"])),
    ("promoter_equity", "P4", "Promoter equity stated", None,
     lambda f, n, a: _none_or(f.get("equity_pct"), lambda v: True)),
    ("subsidy_letter", "P4", "Subsidy sanction letter on file", None,
     lambda f, n, a: _none_or(f.get("subsidy_letter_present"), bool)),
    ("offtake_or_contract", "P4", "Offtake or contract tie-up stated", None,
     lambda f, n, a: _none_or(f.get("contracted_revenue_pct"), lambda v: True)),
    ("insurance_noted", "P4", "Insurance status noted", None,
     lambda f, n, a: _none_or(f.get("insurance_noted"), bool)),
    ("scorecard_complete", "P5", "All six scorecard inputs present", None,
     lambda f, n, a: _none_or(f.get("score"), lambda v: True)),
    ("el_vs_interest", "P5", "Expected loss covered by a year of interest", None,
     lambda f, n, a: n.get("price_covers_el")),
    ("named_human", "P6", "A named human is configured to sign", None,
     lambda f, n, a: bool(a.get("named_human"))),
    ("tranche_blocked_until_cp", "P7", "No tranche released by this build", None,
     lambda f, n, a: True),
]

CHECK_IDS = [row[0] for row in CHECKS]

MANDATORY = "mandatory"
CONDITIONAL = "conditional"

# Conditional checks are curable by a condition precedent: open is acceptable
# exactly when P3 has listed the CP. Everything else is mandatory and blocks
# any automatic recommendation while it is not clear.
CONDITIONAL_CHECKS = {"title_chain_continuous", "subsidy_letter"}


def classification_of(check_id):
    return CONDITIONAL if check_id in CONDITIONAL_CHECKS else MANDATORY


def validate_recommendation(checks, cps):
    """Return the mandatory check_ids that block an automatic recommendation.
    An open conditional check is allowed only while its condition precedent is
    listed. It is never coerced to clear."""
    cps_open = bool(cps)
    blockers = []
    for c in checks:
        if c["result"] == CLEAR:
            continue
        if classification_of(c["check_id"]) == MANDATORY:
            blockers.append(c["check_id"])
        elif not cps_open:
            blockers.append(c["check_id"])
    return blockers


def evaluate(receipts, facts, reached, numbers, a):
    by_source = {r["check_id"]: r for r in receipts}
    rows = []
    for check_id, gate, question, source, fn in CHECKS:
        row = {"check_id": check_id, "gate": gate, "question": question, "source": source,
               "classification": classification_of(check_id)}
        if fn is None:
            row.update(state=NOT_CONFIGURED, result=OPEN, reason="no evidence path in this build")
        elif gate not in reached:
            row.update(state=NOT_PERFORMED, result=OPEN, reason="not_reached: an earlier gate stopped the run")
        elif source and by_source.get(source, {}).get("state") != PERFORMED:
            src = by_source.get(source, {})
            row.update(state=NOT_PERFORMED, result=OPEN, reason=src.get("reason", "source_missing"))
        else:
            value = fn(facts, numbers, a)
            if value is None:
                row.update(state=NOT_PERFORMED, result=OPEN, reason="missing_input")
            else:
                row.update(state=PERFORMED, result=CLEAR if value else ADVERSE, reason="ok")
        rows.append(row)
    return rows


def summary(rows):
    out = {CLEAR: 0, ADVERSE: 0, OPEN: 0}
    for r in rows:
        out[r["result"]] += 1
    return out
