import unittest
from fractions import Fraction

from core.financials import (
    band_from_score, cover_ratio, dscr_stressed, lgd_from_cover, scorecard,
)
from core.halt import load_assumptions


class RiskMaths(unittest.TestCase):
    def setUp(self):
        self.a = load_assumptions()

    def test_dscr_for_happy_inputs_is_near_1_5(self):
        d = dscr_stressed(1_000_000, "0.6", 278_000, self.a)
        self.assertGreater(d, Fraction(149, 100))
        self.assertLess(d, Fraction(151, 100))

    def test_dscr_missing_or_zero_debt_service_is_unknown_not_infinite(self):
        self.assertIsNone(dscr_stressed(1_000_000, "0.6", 0, self.a))
        self.assertIsNone(dscr_stressed(1_000_000, "0.6", None, self.a))

    def test_cover_uses_lower_of_valuation_and_guidance(self):
        c = cover_ratio(900_000, 800_000, self.a)
        self.assertEqual(c, Fraction(800_000 * 55, 100 * 200_000))
        self.assertEqual(c, Fraction(22, 10))

    def test_cover_missing_valuation_is_unknown(self):
        self.assertIsNone(cover_ratio(None, 800_000, self.a))

    def test_lgd_grid(self):
        self.assertEqual(lgd_from_cover(Fraction(22, 10), self.a), Fraction("0.25"))
        self.assertEqual(lgd_from_cover(Fraction(16, 10), self.a), Fraction("0.35"))
        self.assertEqual(lgd_from_cover(Fraction(13, 10), self.a), Fraction("0.50"))
        self.assertEqual(lgd_from_cover(Fraction(5, 10), self.a), Fraction("0.65"))

    def test_scorecard_strong_file_is_band_a(self):
        score, _ = scorecard({
            "cover_ratio": Fraction(22, 10), "equity_pct": 30, "years_in_activity": 6,
            "contracted_revenue_pct": 80, "existing_debt_service_ratio": Fraction(1, 10),
            "dscr_stressed": Fraction(15, 10),
        })
        self.assertEqual(score, 28)
        self.assertEqual(band_from_score(score), "A")

    def test_scorecard_missing_input_is_unknown_not_low_band(self):
        score, parts = scorecard({
            "cover_ratio": Fraction(22, 10), "equity_pct": None, "years_in_activity": 6,
            "contracted_revenue_pct": 80, "existing_debt_service_ratio": Fraction(1, 10),
            "dscr_stressed": Fraction(15, 10),
        })
        self.assertIsNone(score)
        self.assertIsNone(band_from_score(score))
        self.assertIsNone(parts["equity_pct"])

    def test_band_boundaries(self):
        self.assertEqual(band_from_score(26), "A")
        self.assertEqual(band_from_score(25), "B")
        self.assertEqual(band_from_score(16), "C")
        self.assertEqual(band_from_score(11), "D")
        self.assertEqual(band_from_score(10), "E")


if __name__ == "__main__":
    unittest.main()
