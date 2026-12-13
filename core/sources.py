PERFORMED = "performed"
NOT_PERFORMED = "not_performed"


def fetch(case, source, key, check_id):
    """Return (value, receipt). A source that timed out returns None and a
    not_performed receipt. It never returns an empty list or a clean result."""
    if case.get("sources", {}).get(source) == "timeout":
        return None, {
            "check_id": check_id,
            "state": NOT_PERFORMED,
            "source": f"timeout:{source}",
            "reason": "timeout",
        }
    return case.get("data", {}).get(key), {
        "check_id": check_id,
        "state": PERFORMED,
        "source": source,
        "reason": "ok",
    }
