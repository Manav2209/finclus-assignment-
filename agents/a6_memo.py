def run(record):
    """A6 — credit memo, rendered from the frozen decision record only.
    It runs after the decision hash exists and cannot change the decision:
    it receives the record, not the claims."""
    n = record.get("numbers") or {}
    halt = record.get("halt", {})
    lines = [
        "CREDIT MEMO (drafted after decision freeze)",
        f"Outcome: {record['outcome']}",
        f"Reason: {record['reason']}",
        f"Risk: band {record.get('band')}  PD {n.get('pd')}  LGD {n.get('lgd')}  "
        f"EL Rs {n.get('el_inr')}  interest Rs {n.get('interest_inr')}  "
        f"price covers EL: {n.get('price_covers_el')}",
        f"Economics: stressed DSCR {n.get('dscr_stressed')}  cover {n.get('cover_ratio')}  "
        f"halt p={halt.get('p_undetected')} crossover={halt.get('crossover')} tripped={halt.get('tripped')}",
    ]
    lines.append("Conditions precedent:")
    cps = record.get("conditions_precedent", [])
    lines.extend(f"  - {cp}" for cp in cps) if cps else lines.append("  - none")
    conflicts = record.get("conflicts", [])
    lines.append("Findings and conflicts:")
    lines.extend(f"  - {c['field']} ({c['resolution']})" for c in conflicts) if conflicts else lines.append("  - none")
    open_checks = [c["check_id"] for c in record.get("checks", []) if c["result"] != "clear"]
    lines.append("Checks not clear: " + (", ".join(open_checks) if open_checks else "none"))
    lines.append(f"Sign-off required by: {record.get('named_human_required')}  "
                 f"signed: {record.get('signed_by')}  tranche released: {record.get('tranche_released')}")
    lines.append(f"Decision hash: {record['decision_hash']}")
    return "\n".join(lines)
