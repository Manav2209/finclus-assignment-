import unittest

from core.gates import UNKNOWN, p3_collateral
from core.sources import NOT_PERFORMED, fetch


class TimeoutIsUnknown(unittest.TestCase):
    def test_timed_out_source_returns_none_and_not_performed(self):
        case = {"sources": {"cersai": "timeout"}, "data": {"cersai": {"charge_undisclosed": False}}}
        value, receipt = fetch(case, "cersai", "cersai", "cersai_search")
        self.assertIsNone(value)
        self.assertEqual(receipt["state"], NOT_PERFORMED)
        self.assertEqual(receipt["reason"], "timeout")

    def test_timed_out_charge_search_makes_collateral_unknown_not_pass(self):
        facts = {"charge_undisclosed": None, "title_gap_years": 0, "subsidy_letter_present": True}
        result = p3_collateral(facts)
        self.assertEqual(result.status, UNKNOWN)
        self.assertTrue(result.blocking)

    def test_no_clean_finding_string_is_produced_on_timeout(self):
        case = {"sources": {"cersai": "timeout"}, "data": {}}
        value, receipt = fetch(case, "cersai", "cersai", "cersai_search")
        self.assertNotIn("no adverse", str(value).lower())
        self.assertNotEqual(value, [])


if __name__ == "__main__":
    unittest.main()
