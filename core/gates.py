from dataclasses import dataclass, field

PASS = "pass"
PASS_WITH_CP = "pass_with_cp"
FAIL = "fail"
UNKNOWN = "unknown"
SKIPPED = "skipped"


@dataclass
class GateResult:
    gate_id: str
    status: str
    reasons: list = field(default_factory=list)
    conditions_precedent: list = field(default_factory=list)

    @property
    def blocking(self):
        return self.status in (FAIL, UNKNOWN)


def _need(facts, keys):
    missing = [k for k in keys if facts.get(k) is None]
    return missing


def p1_eligibility(facts):
    missing = _need(facts, ["scheme_eligible", "entity_eligible", "promoter_kyc"])
    if missing:
        return GateResult("P1", UNKNOWN, [f"missing: {', '.join(missing)}"])
    if not (facts["scheme_eligible"] and facts["entity_eligible"] and facts["promoter_kyc"]):
        return GateResult("P1", FAIL, ["Not eligible for this scheme on the documents provided."])
    return GateResult("P1", PASS)


def p2_identity(facts):
    missing = _need(facts, ["identity_established", "undisclosed_liability"])
    if missing:
        return GateResult("P2", UNKNOWN, [f"missing: {', '.join(missing)}"])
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
    if facts.get("dscr_stressed") is None:
        return GateResult("P4", UNKNOWN, ["DSCR inputs missing"])
    if facts["dscr_stressed"] < dscr_floor:
        return GateResult("P4", FAIL, ["Stressed DSCR is below the floor."])
    return GateResult("P4", PASS)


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
