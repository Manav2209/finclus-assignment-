CLASS_RANK = {"instrument": 0, "derived": 1, "narrative": 2}


def _best_class(classes):
    return min(classes, key=lambda c: CLASS_RANK.get(c, 9))


def resolve_fields(claims):
    """A5 — disagreement over the same field. Returns (fields, conflicts, notes).

    R4: two claims with the same doc_id are one witness. Same value twice is
    corroboration, not conflict.
    R1: different evidence classes -> the higher class wins, and it is recorded.
    R5: same class, different values, different documents -> unresolved. The fact
    becomes None (unknown), and both facts are kept for the human. Nothing is
    silently overwritten, and nothing is averaged.
    """
    by_field = {}
    for c in claims:
        by_field.setdefault(c["field"], []).append(c)

    fields, conflicts, notes = {}, [], []
    for field, group in by_field.items():
        witnesses = {}
        for c in group:
            witnesses.setdefault((c.get("doc_id"), c["value"]), c)
        values = {c["value"] for c in witnesses.values()}
        docs = {c.get("doc_id") for c in witnesses.values()}

        if len(values) == 1:
            fields[field] = group[0]["value"]
            continue

        if len(docs) == 1:
            fields[field] = None
            notes.append(("inconsistent_source", field))
            continue

        classes = {c["evidence_class"] for c in witnesses.values()}
        if len(classes) > 1:
            best = _best_class(classes)
            winner = next(c for c in witnesses.values() if c["evidence_class"] == best)
            fields[field] = winner["value"]
            notes.append(("r1_class_precedence", field))
            continue

        ordered = sorted(witnesses.values(), key=lambda c: c["doc_id"])
        first, second = ordered[0], ordered[1]
        conflicts.append({
            "field": field,
            "fact_a": {"value": first["value"], "doc_id": first["doc_id"],
                       "class": first["evidence_class"]},
            "fact_b": {"value": second["value"], "doc_id": second["doc_id"],
                       "class": second["evidence_class"]},
            "rule_id": "R5",
            "rule_text": ("Two independent witnesses disagree on the same field. "
                          "Unresolved: the fact is unknown, both values kept for the human."),
            "resolution": "unknown",
        })
        fields[field] = None
        notes.append(("r5_unresolved_conflict", field))
    return fields, conflicts, notes
