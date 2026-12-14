from core.sources import fetch
from core.types import make_claim


def run(case):
    bureau, r_bureau = fetch(case, "bureau", "bureau", "bureau_pulled")
    _, r_gst = fetch(case, "gst_portal", "gst_portal", "gst_corroboration")
    kyc = case["data"]["kyc"]
    statement = case["data"]["statement"]

    undisclosed = None
    if bureau is not None:
        undisclosed = bureau["facility_present"] and not statement["emi_serviced"]

    claims = [
        make_claim("A2", "identity_established", kyc["pan_gst_match"], "d_kyc", "instrument"),
        make_claim("A2", "beneficial_owner", kyc["beneficial_owner"], "d_kyc", "instrument"),
        make_claim("A2", "undisclosed_liability", undisclosed, "d_bureau", "derived"),
    ]
    return claims, [r_bureau, r_gst]
