def make_claim(agent, field, value, doc_id, evidence_class, recompute_failed=False):
    """What an agent may emit. model_version and confidence are always None here:
    the binder drops anything that sets them, and no agent sets them."""
    return {
        "agent_id": agent,
        "field": field,
        "value": value,
        "doc_id": doc_id,
        "evidence_class": evidence_class,
        "model_version": None,
        "confidence": None,
        "recompute_failed": recompute_failed,
    }
