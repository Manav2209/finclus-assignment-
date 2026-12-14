REVIEWABLE = ("halt_for_human", "recommend_sanction", "recommend_conditional_sanction")
ACTIONS = ("approve", "reject", "override")
_STATUS = {"approve": "approved", "reject": "rejected", "override": "overridden"}


def review(decision, officer, action, note="", reviewed_at=None):
    """Officer review of a frozen decision. The original record is never mutated:
    the returned record carries the review, and the original decision_hash is
    preserved inside it. A tranche is never released by this build."""
    if decision["outcome"] not in REVIEWABLE:
        raise ValueError(f"Outcome '{decision['outcome']}' does not need officer review.")
    if not isinstance(officer, str) or not officer.strip():
        raise ValueError("A named officer is required.")
    if action not in ACTIONS:
        raise ValueError(f"Unknown review action: {action}")
    if action == "override" and not note.strip():
        raise ValueError("An override requires a note.")

    record = dict(decision)
    record["review"] = {
        "action": action,
        "status": _STATUS[action],
        "approved_by": officer if action in ("approve", "override") else None,
        "signed_by": officer if action == "approve" else None,
        "note": note,
        "reviewed_at": reviewed_at,
        "original_decision_hash": decision["decision_hash"],
        "tranche_released": False,
    }
    return record
