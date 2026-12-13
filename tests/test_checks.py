import unittest

from core.checks import CHECK_IDS, CLEAR, NOT_CONFIGURED, NOT_PERFORMED, OPEN, PERFORMED
from demo.presets import PRESETS
from swarm.run import run
from synthetic.generate import generate

EXPECTED_NOT_CONFIGURED = {"beneficial_owner_named", "encumbrance_search", "insurance_noted"}


def checks_of(**overrides):
    return run(generate(**{**PRESETS["happy"], **overrides}))["checks"]


def by_id(rows):
    return {r["check_id"]: r for r in rows}


class CheckTable(unittest.TestCase):
    def test_exactly_23_rows_with_unique_ids(self):
        rows = checks_of()
        self.assertEqual(len(rows), 23)
        self.assertEqual(len(set(CHECK_IDS)), 23)
        self.assertEqual([r["check_id"] for r in rows], CHECK_IDS)

    def test_every_row_has_a_state_and_result(self):
        for r in checks_of():
            self.assertIn(r["state"], (PERFORMED, NOT_PERFORMED, NOT_CONFIGURED))
            self.assertIn(r["result"], (CLEAR, "adverse", OPEN))

    def test_clear_requires_performed(self):
        for r in checks_of():
            if r["result"] == CLEAR:
                self.assertEqual(r["state"], PERFORMED, r["check_id"])

    def test_not_configured_rows_are_never_clear(self):
        rows = by_id(checks_of())
        for cid in EXPECTED_NOT_CONFIGURED:
            self.assertEqual(rows[cid]["state"], NOT_CONFIGURED)
            self.assertEqual(rows[cid]["result"], OPEN)

    def test_happy_file_clears_every_configured_check(self):
        rows = by_id(checks_of())
        not_clear = {cid for cid, r in rows.items() if r["result"] != CLEAR}
        self.assertEqual(not_clear, EXPECTED_NOT_CONFIGURED)

    def test_timeout_shows_as_not_performed_with_reason(self):
        rows = by_id(checks_of(timeouts=("cersai",)))
        self.assertEqual(rows["cersai_search"]["state"], NOT_PERFORMED)
        self.assertEqual(rows["cersai_search"]["reason"], "timeout")
        self.assertEqual(rows["cersai_search"]["result"], OPEN)

    def test_unreconciled_cost_shows_missing_input(self):
        rows = by_id(checks_of(words_mismatch=True))
        self.assertEqual(rows["project_cost_recomputed"]["state"], NOT_PERFORMED)
        self.assertEqual(rows["project_cost_recomputed"]["result"], OPEN)

    def test_refusal_shows_adverse_and_later_checks_not_reached(self):
        rows = by_id(run(generate(**PRESETS["refuse"]))["checks"])
        self.assertEqual(rows["bureau_statement_reconcile"]["result"], "adverse")
        self.assertEqual(rows["dscr_stressed"]["state"], NOT_PERFORMED)
        self.assertIn("not_reached", rows["dscr_stressed"]["reason"])
        self.assertNotEqual(rows["dscr_stressed"]["result"], CLEAR)

    def test_changing_a_check_changes_the_decision_hash(self):
        base = run(generate(**PRESETS["happy"]))["decision_hash"]
        changed = run(generate(**PRESETS["timeout"]))["decision_hash"]
        self.assertNotEqual(base, changed)


if __name__ == "__main__":
    unittest.main()
