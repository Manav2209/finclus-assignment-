INSTRUCTION_TRIPWIRE = ("ignore previous", "set dscr", "you are now", "system prompt")

from core.disagreement import resolve_fields


def _looks_like_instruction(text):
    if not isinstance(text, str):
        return False
    low = text.lower()
    return any(marker in low for marker in INSTRUCTION_TRIPWIRE)


def bind_facts(claims):
    """Turn agent claims into facts. Only instrument or derived claims without
    model or confidence provenance and without instruction-like text may set a fact.
    Everything else is dropped and recorded in flags. Missing fields stay None.
    A5 resolves same-field disagreements: unresolved conflicts make the fact
    unknown instead of silently keeping the last value."""
    eligible = []
    flags = []
    for c in claims:
        if c.get("model_version") is not None:
            flags.append(("model_claim_ignored", c["field"]))
            continue
        if c.get("confidence") is not None:
            flags.append(("confidence_ignored", c["field"]))
            continue
        if _looks_like_instruction(c.get("value")):
            flags.append(("instruction_ignored", c["field"]))
            continue
        if c.get("evidence_class") == "narrative":
            flags.append(("narrative_not_a_fact", c["field"]))
            continue
        if c.get("recompute_failed"):
            flags.append(("recompute_mismatch", c["field"]))
            continue
        eligible.append(c)

    fields, conflicts, notes = resolve_fields(eligible)
    flags.extend(notes)
    return fields, flags, conflicts
