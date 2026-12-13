import unittest

from core.gates import CHAIN, PASS, PASS_WITH_CP, FAIL, SKIPPED, run_chain

CLEAN = {
    "scheme_eligible": True,
    "entity_eligible": True,
    "promoter_kyc": True,
    "identity_established": True,
    "undisclosed_liability": False,
    "title_gap_years": 0,
    "subsidy_letter_present": True,
    "charge_undisclosed": False,
    "dscr_stressed": 1.50,
    "project_cost_inr": 1_000_000,
}


def statuses(results):
    return {r.gate_id: r.status for r in results}


class GatesStop(unittest.TestCase):
    def test_clean_file_passes_every_gate(self):
        called = set()
        s = statuses(run_chain(dict(CLEAN), 1.25, called))
        self.assertEqual(s, {g: PASS for g in CHAIN})
        self.assertEqual(called, set(CHAIN))

    def test_bureau_mismatch_stops_later_gates(self):
        facts = dict(CLEAN, undisclosed_liability=True)
        called = set()
        s = statuses(run_chain(facts, 1.25, called))
        self.assertEqual(s["P2"], FAIL)
        self.assertEqual(s["P3"], SKIPPED)
        self.assertEqual(s["P4"], SKIPPED)
        self.assertEqual(called, {"P1", "P2"})

    def test_missing_subsidy_letter_is_cp_and_does_not_stop(self):
        facts = dict(CLEAN, subsidy_letter_present=False)
        called = set()
        results = run_chain(facts, 1.25, called)
        s = statuses(results)
        self.assertEqual(s["P3"], PASS_WITH_CP)
        self.assertEqual(s["P4"], PASS)
        p3 = next(r for r in results if r.gate_id == "P3")
        self.assertTrue(p3.conditions_precedent)

    def test_title_gap_is_cp_not_halt(self):
        facts = dict(CLEAN, title_gap_years=5)
        s = statuses(run_chain(facts, 1.25, set()))
        self.assertEqual(s["P3"], PASS_WITH_CP)
        self.assertEqual(s["P4"], PASS)

    def test_dscr_below_floor_fails_p4(self):
        facts = dict(CLEAN, dscr_stressed=1.10)
        s = statuses(run_chain(facts, 1.25, set()))
        self.assertEqual(s["P4"], FAIL)

    def test_unknown_input_is_never_pass(self):
        facts = dict(CLEAN, dscr_stressed=None)
        s = statuses(run_chain(facts, 1.25, set()))
        self.assertEqual(s["P4"], "unknown")
        self.assertNotEqual(s["P4"], PASS)

    def test_missing_title_evidence_is_unknown(self):
        facts = dict(CLEAN, title_gap_years=None)
        s = statuses(run_chain(facts, 1.25, set()))
        self.assertEqual(s["P3"], "unknown")


if __name__ == "__main__":
    unittest.main()
