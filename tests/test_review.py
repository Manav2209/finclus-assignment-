import unittest

from core.review import ACTIONS, REVIEWABLE, review
from demo.presets import PRESETS
from swarm.run import run
from synthetic.generate import generate


def fresh(name="refuse"):
    return run(generate(**PRESETS[name]))


class OfficerReview(unittest.TestCase):
    def test_only_human_review_outcomes_can_be_reviewed(self):
        for outcome in REVIEWABLE:
            d = dict(fresh(), outcome=outcome)
            r = review(d, "manav", "approve")
            self.assertEqual(r["review"]["status"], "approved")
        with self.assertRaises(ValueError):
            review(dict(fresh("refuse"), outcome="decline"), "manav", "approve")

    def test_officer_must_be_named(self):
        d = fresh()
        with self.assertRaises(ValueError):
            review(d, "", "approve")
        with self.assertRaises(ValueError):
            review(d, "   ", "approve")

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ValueError):
            review(fresh(), "manav", "auto-decide")

    def test_override_requires_a_note(self):
        with self.assertRaises(ValueError):
            review(fresh(), "manav", "override")
        r = review(fresh(), "manav", "override", note="Cover verified by site visit.")
        self.assertEqual(r["review"]["status"], "overridden")
        self.assertIsNone(r["review"]["signed_by"])

    def test_approval_signs_and_preserves_the_original_hash(self):
        d = fresh()
        original_hash = d["decision_hash"]
        r = review(d, "manav", "approve", note="Both documents read.")
        self.assertEqual(r["review"]["signed_by"], "manav")
        self.assertEqual(r["review"]["original_decision_hash"], original_hash)
        self.assertEqual(d["decision_hash"], original_hash)
        self.assertNotIn("review", d)
        self.assertFalse(r["review"]["tranche_released"])

    def test_rejection_records_no_signature(self):
        r = review(fresh(), "manav", "reject", note="Title gap unresolved.")
        self.assertEqual(r["review"]["status"], "rejected")
        self.assertIsNone(r["review"]["signed_by"])

    def test_decline_needs_no_review(self):
        d = fresh("refuse")
        self.assertEqual(d["outcome"], "halt_for_human")
        self.assertIn("approve", ACTIONS)


if __name__ == "__main__":
    unittest.main()
