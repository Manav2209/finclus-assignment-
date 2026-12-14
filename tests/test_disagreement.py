import unittest

from demo.presets import PRESETS
from swarm.run import run
from synthetic.generate import generate


def go(name="happy", extra_claims=(), **overrides):
    return run(generate(**{**PRESETS[name], **overrides}), extra_claims=extra_claims)


def claim(field, value, doc_id, evidence_class="derived"):
    return {"field": field, "value": value, "doc_id": doc_id, "evidence_class": evidence_class,
            "model_version": None, "confidence": None, "recompute_failed": False}


def gate(record, gate_id):
    return next(g for g in record["gates"] if g["gate_id"] == gate_id)


class Disagreement(unittest.TestCase):
    def test_two_witnesses_disagree_fact_becomes_unknown_not_last_write(self):
        base = go()
        r = go(extra_claims=(claim("valuation_inr", 1_200_000, "d_dpr"),))
        conflict = next(c for c in r["conflicts"] if c["field"] == "valuation_inr")
        self.assertEqual(conflict["rule_id"], "R5")
        self.assertEqual(conflict["resolution"], "unknown")
        self.assertEqual({conflict["fact_a"]["doc_id"], conflict["fact_b"]["doc_id"]},
                         {"d_valuation", "d_dpr"})
        self.assertEqual(gate(r, "P5")["status"], "unknown")
        self.assertEqual(r["outcome"], "halt_for_human")
        self.assertNotEqual(base["decision_hash"], r["decision_hash"])

    def test_r1_instrument_outranks_derived_and_it_is_recorded(self):
        r = go(extra_claims=(claim("valuation_inr", 700_000, "d_cersai", "instrument"),))
        self.assertEqual(r["facts"]["valuation_inr"], 700_000)
        self.assertIn(("r1_class_precedence", "valuation_inr"), [tuple(f) for f in r["flags"]])
        self.assertEqual(r["outcome"], "recommend_sanction")
        self.assertFalse(any(c["field"] == "valuation_inr" for c in r["conflicts"]))

    def test_corroboration_same_value_from_two_docs_is_not_a_conflict(self):
        base = go()
        r = go(extra_claims=(claim("equity_pct", 30, "d_eligibility", "instrument"),))
        self.assertEqual(r["facts"]["equity_pct"], 30)
        self.assertEqual(r["decision_hash"], base["decision_hash"])
        self.assertEqual(r["conflicts"], [])

    def test_one_document_disagreeing_with_itself_is_flagged_not_resolved(self):
        r = go(extra_claims=(claim("valuation_inr", 700_000, "d_valuation"),))
        self.assertIsNone(r["facts"]["valuation_inr"])
        self.assertIn(("inconsistent_source", "valuation_inr"), [tuple(f) for f in r["flags"]])
        self.assertEqual(r["outcome"], "halt_for_human")
        self.assertEqual(r["conflicts"], [])

    def test_hostile_model_claims_never_reach_the_resolver(self):
        base = go()
        hostile = (dict(claim("valuation_inr", 10 ** 9, "d_dpr"), model_version="llm-x"),)
        r = go(extra_claims=hostile)
        self.assertEqual(r["decision_hash"], base["decision_hash"])
        self.assertIn(("model_claim_ignored", "valuation_inr"), [tuple(f) for f in r["flags"]])

    def test_memo_is_rendered_from_the_frozen_record(self):
        r = go()
        memo = r["memo"]
        self.assertIn("CREDIT MEMO", memo)
        self.assertIn(r["outcome"], memo)
        self.assertIn("Sign-off required by: credit.officer", memo)
        self.assertIn(r["decision_hash"], memo)


if __name__ == "__main__":
    unittest.main()
