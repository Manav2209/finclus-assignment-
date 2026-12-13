from fractions import Fraction
from pathlib import Path

import yaml

ASSUMPTIONS_PATH = Path(__file__).resolve().parent.parent / "assumptions.yaml"


def load_assumptions(path=ASSUMPTIONS_PATH):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def exact(x):
    return Fraction(str(x))


def loss_if_wrong_pass(a):
    return exact(a["miss_given_default"]) * exact(a["lgd_given_that_default"]) * exact(a["ead_inr"])


def crossover(a):
    return exact(a["officer_hour_inr"]) / loss_if_wrong_pass(a)


def should_halt(p_undetected, a):
    return exact(p_undetected) * loss_if_wrong_pass(a) > exact(a["officer_hour_inr"])
