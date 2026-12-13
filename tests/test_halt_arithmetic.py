import unittest
from fractions import Fraction

from core.financials import expected_loss, gross_interest, opex, price_covers_el
from core.halt import crossover, load_assumptions, loss_if_wrong_pass, should_halt


class HaltArithmetic(unittest.TestCase):
    def setUp(self):
        self.a = load_assumptions()

    def test_loss_if_wrong_pass_is_40000(self):
        self.assertEqual(loss_if_wrong_pass(self.a), Fraction(40000))

    def test_crossover_is_900_over_40000(self):
        self.assertEqual(crossover(self.a), Fraction(900, 40000))
        self.assertEqual(crossover(self.a), Fraction(9, 400))

    def test_should_halt_below_and_above_crossover(self):
        self.assertFalse(should_halt("0.01", self.a))
        self.assertTrue(should_halt("0.05", self.a))

    def test_band_d_expected_loss_is_18000(self):
        el = expected_loss(self.a["pd_by_band"]["D"], "0.50", self.a["ead_inr"])
        self.assertEqual(el, Fraction(18000))

    def test_gross_interest_is_11550(self):
        self.assertEqual(gross_interest(self.a), Fraction(11550))

    def test_opex_is_3000(self):
        self.assertEqual(opex(self.a), Fraction(3000))

    def test_band_d_price_does_not_cover_el(self):
        el = expected_loss(self.a["pd_by_band"]["D"], "0.50", self.a["ead_inr"])
        self.assertFalse(price_covers_el(el, self.a))

    def test_band_a_price_covers_el(self):
        el = expected_loss(self.a["pd_by_band"]["A"], "0.35", self.a["ead_inr"])
        self.assertEqual(el, Fraction(700))
        self.assertTrue(price_covers_el(el, self.a))


if __name__ == "__main__":
    unittest.main()
