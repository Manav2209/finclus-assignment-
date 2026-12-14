import hashlib
import json
from fractions import Fraction

SIGNING_OUTCOMES = ("recommend_sanction", "recommend_conditional_sanction")


def plain(x):
    if isinstance(x, Fraction):
        return float(x)
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    return x


def freeze(outcome, reason, gates, receipts, facts, numbers, halt, cps, flags, ledger_events,
           model_versions_consulted, named_human, conflicts=(), checks=(), assumptions_sha=""):
    if outcome in SIGNING_OUTCOMES and model_versions_consulted:
        raise RuntimeError("A model version was consulted on a recommendation. Refusing to freeze.")

    hashed = {
        "outcome": outcome,
        "numbers": plain(numbers),
        "gate_status": {g["gate_id"]: g["status"] for g in gates},
        "facts": plain(facts),
        "receipts": [(r["check_id"], r["state"], r["reason"]) for r in receipts],
        "halt_p": halt["p_undetected"],
        "cps": cps,
        "conflicts": [(c["field"], c["resolution"]) for c in conflicts],
        "checks": [(c["check_id"], c["state"], c["result"]) for c in checks],
        "assumptions_sha": assumptions_sha,
    }
    digest = hashlib.sha256(json.dumps(hashed, sort_keys=True, default=str).encode()).hexdigest()

    return {
        "outcome": outcome,
        "reason": reason,
        "band": numbers.get("band"),
        "numbers": plain(numbers),
        "gates": gates,
        "receipts": receipts,
        "halt": plain(halt),
        "conditions_precedent": cps,
        "tranche_released": False,
        "signed_by": None,
        "named_human_required": named_human,
        "model_versions_consulted": model_versions_consulted,
        "facts": plain(facts),
        "conflicts": list(conflicts),
        "checks": list(checks),
        "assumptions_sha": assumptions_sha,
        "flags": flags,
        "ledger": ledger_events,
        "decision_hash": digest,
    }
