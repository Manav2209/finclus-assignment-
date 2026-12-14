from agents import a1_intake, a2_identity, a3_title, a4_techno, a6_memo
from core.bind import bind_facts
from core.checks import evaluate, validate_recommendation
from core.decision import freeze
from core.financials import (
    band_from_score, cover_ratio, dscr_stressed, expected_loss, gross_interest,
    lgd_from_cover, opex, price_covers_el, scorecard,
)
from core.gates import (
    SKIPPED, GateResult, p1_eligibility, p2_identity, p3_collateral, p4_appraisal,
    p5_risk, p6_sanction, p7_servicing,
)
from core.halt import ASSUMPTIONS_PATH, crossover, load_assumptions, loss_if_wrong_pass, should_halt
from core.ledger import Ledger

import hashlib

GATE_IDS = ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]
STAGES = [
    ("A1", a1_intake.run, "P1"),
    ("A2", a2_identity.run, "P2"),
    ("A3", a3_title.run, "P3"),
    ("A4", a4_techno.run, "P4"),
]


def derive(f, a):
    cover = cover_ratio(f.get("valuation_inr"), f.get("guidance_inr"), a)
    lgd = lgd_from_cover(cover, a)
    dscr = dscr_stressed(f.get("revenue_inr"), f.get("margin"), f.get("debt_service_inr"), a)
    score, parts = scorecard({
        "cover_ratio": cover,
        "equity_pct": f.get("equity_pct"),
        "years_in_activity": f.get("years_in_activity"),
        "contracted_revenue_pct": f.get("contracted_revenue_pct"),
        "existing_debt_service_ratio": f.get("existing_debt_service_ratio"),
        "dscr_stressed": dscr,
    })
    return {
        "cover_ratio": cover,
        "lgd": lgd,
        "dscr_stressed": dscr,
        "score": score,
        "band": band_from_score(score),
    }


def halt_test(receipts, a):
    timed_out = any(r["reason"] == "timeout" for r in receipts)
    p = a["p_undetected_timeout"] if timed_out else 0
    return {
        "p_undetected": p,
        "loss_if_wrong_pass_inr": loss_if_wrong_pass(a),
        "crossover": crossover(a),
        "tripped": should_halt(p, a),
    }


def _numbers(facts, a):
    band = facts["band"]
    pd = a["pd_by_band"][band]
    el = expected_loss(pd, facts["lgd"], a["ead_inr"])
    return {
        "band": band,
        "score": facts["score"],
        "pd": pd,
        "lgd": facts["lgd"],
        "el_inr": el,
        "interest_inr": gross_interest(a),
        "opex_inr": opex(a),
        "price_covers_el": price_covers_el(el, a),
        "dscr_stressed": facts["dscr_stressed"],
        "cover_ratio": facts["cover_ratio"],
    }


def _gate_dict(g):
    return {
        "gate_id": g.gate_id,
        "status": g.status,
        "reasons": g.reasons,
        "conditions_precedent": g.conditions_precedent,
        "decline": g.decline,
    }


def _conflict(docs):
    bureau, statement = docs["d_bureau"], docs["d_statement"]
    return {
        "field": "bureau_facility_vs_statement_emi",
        "fact_a": {"value": "facility on bureau", "doc_id": bureau["doc_id"],
                   "as_of": bureau["as_of"], "class": bureau["evidence_class"]},
        "fact_b": {"value": "no EMI debit in statement", "doc_id": statement["doc_id"],
                   "as_of": statement["as_of"], "class": statement["evidence_class"]},
        "rule_id": "NOT_A_PRECEDENCE",
        "rule_text": ("Different questions: the bureau answers whether the facility exists, "
                      "the statement answers whether it is serviced. Neither wins. "
                      "The conflict is surfaced as a finding."),
        "resolution": "finding_halts_p2",
    }


def run(case, a=None, extra_claims=()):
    a = a or load_assumptions()
    ledger = Ledger()
    docs = {d["doc_id"]: d for d in case["documents"]}
    claims = list(extra_claims)
    receipts = []
    conflicts = []
    gates = {}
    facts = {}
    flags = []
    stop = None

    def gather(agent_id, fn):
        new_claims, new_receipts = fn(case)
        claims.extend(new_claims)
        receipts.extend(new_receipts)
        ledger.log("machine", "agent_finished", agent=agent_id)
        facts, flags, field_conflicts = bind_facts(claims)
        conflicts.extend(field_conflicts)
        return facts, flags

    gate_fns = {
        "P1": lambda f: p1_eligibility(f),
        "P2": lambda f: p2_identity(f),
        "P3": lambda f: p3_collateral(f),
        "P4": lambda f: p4_appraisal(f, a["dscr_floor"]),
    }

    for agent_id, fn, gate_id in STAGES:
        facts, flags = gather(agent_id, fn)
        if agent_id == "A4":
            facts.update(derive(facts, a))
        if agent_id == "A2" and facts.get("undisclosed_liability"):
            conflicts.append(_conflict(docs))
        result = gate_fns[gate_id](facts)
        gates[gate_id] = result
        ledger.log("machine", "gate_evaluated", gate=gate_id, status=result.status)
        if result.blocking:
            stop = gate_id
            break

    halt = halt_test(receipts, a)

    if stop is None:
        gates["P5"] = p5_risk(facts, a)
        ledger.log("machine", "gate_evaluated", gate="P5", status=gates["P5"].status)
        if gates["P5"].blocking:
            stop = "P5"

    if stop is None and halt["tripped"]:
        stop = "HALT"
        ledger.log("machine", "halt_tripped", p_undetected=halt["p_undetected"])

    if stop is None:
        gates["P6"] = p6_sanction(a["named_human"])
        ledger.log("machine", "gate_evaluated", gate="P6", status=gates["P6"].status)
        if gates["P6"].blocking:
            stop = "P6"

    if stop is None:
        gates["P7"] = p7_servicing(gates["P3"])
        ledger.log("machine", "gate_evaluated", gate="P7", status=gates["P7"].status)

    cps = gates["P3"].conditions_precedent if "P3" in gates else []

    numbers = _numbers(facts, a) if facts.get("band") and facts.get("lgd") is not None else {}
    numbers.setdefault("band", facts.get("band"))

    gate_list = [_gate_dict(gates.get(gid, GateResult(gid, SKIPPED))) for gid in GATE_IDS]
    checks = evaluate(receipts, facts, set(gates), numbers, a)

    if stop is None:
        blockers = validate_recommendation(checks, cps)
        if blockers:
            outcome = "halt_for_human"
            reason = ("Coverage incomplete. Mandatory checks not clear: "
                      + ", ".join(blockers) + ".")
        elif cps:
            outcome = "recommend_conditional_sanction"
            reason = "Recommended with conditions precedent. The tranche stays blocked until each is met."
        else:
            outcome = "recommend_sanction"
            reason = "All gates clear. Recommended for the named human to sign."
    elif stop == "HALT":
        outcome = "halt_for_human"
        reason = "Expected loss on a wrong pass is above the officer cost of escalating. A person decides."
    else:
        g = gates[stop]
        outcome = "decline" if g.decline else "halt_for_human"
        reason = " ".join(g.reasons)

    assumptions_sha = hashlib.sha256(ASSUMPTIONS_PATH.read_bytes()).hexdigest()[:12]

    record = freeze(
        outcome=outcome,
        reason=reason,
        gates=gate_list,
        receipts=receipts,
        facts=facts,
        numbers=numbers,
        halt=halt,
        cps=cps,
        flags=flags,
        ledger_events=ledger.events,
        model_versions_consulted=[],
        named_human=a["named_human"],
        conflicts=conflicts,
        checks=checks,
        assumptions_sha=assumptions_sha,
    )
    record["memo"] = a6_memo.run(record)
    return record
