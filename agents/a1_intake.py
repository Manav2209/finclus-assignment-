from core.types import make_claim

UNTRUSTED_CHANNELS = ("whatsapp", "voice")


def run(case):
    claims = []
    for doc in case["documents"]:
        if doc["channel"] in UNTRUSTED_CHANNELS:
            claims.append(make_claim("A1", "untrusted_channel", True, doc["doc_id"], "narrative"))
    elig = case["data"]["eligibility"]
    for field in ("scheme_eligible", "entity_eligible", "promoter_kyc"):
        claims.append(make_claim("A1", field, elig[field], "d_eligibility", "instrument"))
    return claims, []
