"""The offer count above "Tout afficher" in the Results tab."""
import unittest

from window.results_tab import offer_count


class OfferCount(unittest.TestCase):
    def test_filtered_shows_both_numbers(self):
        text = offer_count(12, 340)
        self.assertIn("12", text)
        self.assertIn("340", text)
        self.assertIn("/", text)

    def test_no_filter_shows_the_total_alone(self):
        text = offer_count(340, 340)
        self.assertIn("340", text)
        self.assertNotIn("/", text)

    def test_one_offer_and_none(self):
        self.assertNotIn("/", offer_count(1, 1))
        self.assertIn("0", offer_count(0, 0))
        self.assertIn("0 / 5", offer_count(0, 5))


if __name__ == "__main__":
    unittest.main()
