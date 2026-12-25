import unittest

from pricing import quote_cents


class PricingBehavior(unittest.TestCase):
    def test_shipping_threshold(self):
        self.assertEqual(quote_cents(1200, 2), 2900)
        self.assertEqual(quote_cents(1200, 3), 3600)


if __name__ == "__main__":
    unittest.main()
