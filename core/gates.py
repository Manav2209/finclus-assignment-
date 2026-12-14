from dataclasses import dataclass, field

from core.financials import expected_loss, price_covers_el

PASS = "pass"
PASS_WITH_CP = "pass_with_cp"
FAIL = "fail"
UNKNOWN = "unknown"
REFER_HUMAN = "refer_human"
SKIPPED = "skipped"


@dataclass
class GateResult:
    gate_id: str
    status: str
    reasons: list = field(default_factory=list)
    conditions_precedent: list = field(default_factory=list)
    decline: bool = False

    @property
    def blocking(self):
        return self.status in (FAIL, UNKNOWN, REFER_HUMAN)


def _need(facts, keys):
    return [k for k in keys if facts.get(k) is None]


def p1_eligibility(facts):
    missing = _need(facts, ["scheme_eligible", "entity_eligible", "promoter_kyc"])
    if missing:
        return GateResult("P1", UNKNOWN, [f"not performed: {', '.join(missing)}"])
    if not (facts["scheme_eligible"] and facts["entity_eligible"] and facts["promoter_kyc"]):
        return GateResult(
            "P1", FAIL, ["Not eligible for this scheme on the documents provided."], decline=True,
        )
    return GateResult("P1", PASS)


def p2_identity(facts):
    missing = _need(facts, ["identity_established", "undisclosed_liability"])
    if missing:
        return GateResult("P2", UNKNOWN, [f"not performed: {', '.join(missing)}"])
    if facts["undisclosed_liability"]:
        return GateResult(
            "P2", FAIL,
            ["A loan appears on the bureau that the statement does not show being serviced."],
        )
    if not facts["identity_established"]:
        return GateResult("P2", FAIL, ["Identity not established."])
    return GateResult("P2", PASS)


def p3_collateral(facts):
    if facts.get("charge_undisclosed"):
        return GateResult("P3", FAIL, ["An existing charge is not disclosed."])
    missing = _need(facts, ["charge_undisclosed", "title_gap_years", "subsidy_letter_present"])
    if missing:
        return GateResult("P3", UNKNOWN, [f"not performed: {', '.join(missing)}"])
    cps = []
    if facts["title_gap_years"] > 0:
        cps.append("Produce the missing title link, or a possession opinion.")
    if not facts["subsidy_letter_present"]:
        cps.append("No tranche until the subsidy sanction letter is on file.")
    if cps:
        return GateResult(
            "P3", PASS_WITH_CP,
            ["Security is not clean. It is known. Tranche stays blocked until the condition is met."],
            cps,
        )
    return GateResult("P3", PASS)


def p4_appraisal(facts, dscr_floor):
    missing = _need(facts, ["dscr_stressed", "project_cost_inr"])
    if missing:
        return GateResult("P4", UNKNOWN, [f"not performed: {', '.join(missing)}"])
    if facts["dscr_stressed"] < dscr_floor:
        return GateResult("P4", FAIL, ["Stressed DSCR is below the floor."], decline=True)
    return GateResult("P4", PASS)


def p5_risk(facts, a):
    missing = _need(facts, ["band", "lgd"])
    if missing:
        return GateResult("P5", UNKNOWN, [f"not performed: {', '.join(missing)}"])
    band = facts["band"]
    if band == "E":
        return GateResult(
            "P5", FAIL, ["The price cannot cover the expected loss on this file."], decline=True,
        )
    el = expected_loss(a["pd_by_band"][band], facts["lgd"], a["ead_inr"])
    if not price_covers_el(el, a):
        return GateResult(
            "P5", FAIL,
            ["Expected loss is above a year of interest. This needs a person, not a higher rate."],
        )
    if band in ("C", "D"):
        return GateResult(
            "P5", REFER_HUMAN,
            [f"Band {band}: referred to a named human with a draft memo. Not an auto-decision."],
        )
    return GateResult("P5", PASS)


def p6_sanction(named_human):
    if not named_human:
        return GateResult("P6", FAIL, ["No named human has signed."])
    return GateResult("P6", PASS)


def p7_servicing(p3):
    if p3.conditions_precedent:
        return GateResult(
            "P7", FAIL, ["Tranche blocked until every condition precedent is met."],
        )
    return GateResult("P7", PASS)


CHAIN = ["P1", "P2", "P3", "P4"]


def run_chain(facts, dscr_floor, called):
    results = []
    stopped = False
    steps = {
        "P1": lambda: p1_eligibility(facts),
        "P2": lambda: p2_identity(facts),
        "P3": lambda: p3_collateral(facts),
        "P4": lambda: p4_appraisal(facts, dscr_floor),
    }
    for gate_id in CHAIN:
        if stopped:
            results.append(GateResult(gate_id, SKIPPED))
            continue
        called.add(gate_id)
        result = steps[gate_id]()
        results.append(result)
        if result.blocking:
            stopped = True
    return results
