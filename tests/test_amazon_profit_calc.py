import unittest

from amazon_profit_calc import ProductEconomics, max_landed_cost


class TestProductEconomics(unittest.TestCase):
    def setUp(self):
        # £18.99 product, 15% referral, £3.42 FBA, £4.10 landed, 20% VAT.
        self.item = ProductEconomics(
            price=18.99, referral_fee_pct=15, fba_fee=3.42,
            landed_cost=4.10, vat_rate=0.20,
        )

    def test_net_price_excludes_vat(self):
        self.assertAlmostEqual(self.item.net_price, 15.825, places=3)

    def test_referral_fee_on_gross_price(self):
        self.assertAlmostEqual(self.item.referral_fee, 2.8485, places=4)

    def test_unit_profit(self):
        expected = 15.825 - 2.8485 - 3.42 - 4.10
        self.assertAlmostEqual(self.item.unit_profit, expected, places=4)

    def test_breakeven_acos_zeroes_profit(self):
        acos = self.item.breakeven_acos
        self.assertAlmostEqual(self.item.profit_at_acos(acos), 0.0, places=9)

    def test_target_acos_leaves_margin(self):
        acos = self.item.target_acos(0.10)
        profit = self.item.profit_at_acos(acos)
        self.assertAlmostEqual(profit / self.item.net_price, 0.10, places=9)

    def test_max_cpc_scales_with_conversion_rate(self):
        self.assertAlmostEqual(
            self.item.max_cpc(0.20), self.item.unit_profit * 0.20, places=9)

    def test_no_vat(self):
        item = ProductEconomics(price=20, referral_fee_pct=15,
                                fba_fee=3, landed_cost=5)
        self.assertEqual(item.net_price, 20)
        self.assertAlmostEqual(item.unit_profit, 9.0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ProductEconomics(price=0, referral_fee_pct=15,
                             fba_fee=3, landed_cost=5)
        with self.assertRaises(ValueError):
            self.item.max_cpc(0)


class TestMaxLandedCost(unittest.TestCase):
    def test_round_trip(self):
        ceiling = max_landed_cost(
            price=18.99, referral_fee_pct=15, fba_fee=3.42,
            target_margin=0.25, vat_rate=0.20,
        )
        item = ProductEconomics(
            price=18.99, referral_fee_pct=15, fba_fee=3.42,
            landed_cost=ceiling, vat_rate=0.20,
        )
        self.assertAlmostEqual(item.margin, 0.25, places=9)


if __name__ == "__main__":
    unittest.main()
