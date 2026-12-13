from fractions import Fraction

from core.halt import exact


def expected_loss(pd, lgd, ead):
    return exact(pd) * exact(lgd) * exact(ead)


def gross_interest(a):
    return exact(a["ead_inr"]) * exact(a["coupon"]) * exact(a["avg_outstanding_fraction"])


def opex(a):
    return exact(a["ead_inr"]) * exact(a["opex_fraction_of_ead"])


def price_covers_el(el, a):
    return el + opex(a) <= gross_interest(a)
