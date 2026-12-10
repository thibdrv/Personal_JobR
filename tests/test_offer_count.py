"""The Results tab: the offer count above "Tout afficher", the City and Experience filters."""
import unittest

from window.results_tab import experience_order, offer_count, place_choices, places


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


class CityFilter(unittest.TestCase):
    def test_each_place_once(self):
        self.assertEqual(places("Nicosia, Limassol, Paphos, Larnaka, Cyprus"),
                         ["Nicosia", "Limassol", "Paphos", "Larnaca", "Cyprus"])

    def test_remote_marks_go_and_spellings_meet(self):
        self.assertEqual(places("Worldwide (Full Remote)"), ["Worldwide"])
        self.assertEqual(places("US Only"), ["United States"])
        self.assertEqual(places("Anywhere in the World"), ["Worldwide"])
        self.assertEqual(places(""), [])

    def test_a_city_counts_for_its_country(self):
        self.assertEqual(places("Limassol"), ["Limassol", "Cyprus"])
        self.assertEqual(places("Europe, Limassol"), ["Europe", "Limassol", "Cyprus"])
        self.assertEqual(places("Ohio (USA)"), ["Ohio (USA)", "United States"])

    def test_choices_most_frequent_first(self):
        choices = place_choices(["Limassol, Cyprus", "Nicosia", "Larnaka, Cyprus", "Limassol", "France"])
        self.assertEqual(choices[:2], ["Cyprus", "Limassol"])
        self.assertEqual(set(choices), {"Cyprus", "Limassol", "Nicosia", "Larnaca", "France"})


class ExperienceFilter(unittest.TestCase):
    def test_order(self):
        shown = ["2+ ans", "junior", "10+ ans", "1+ ans", "0+ ans"]
        self.assertEqual(sorted(shown, key=experience_order), ["junior", "0+ ans", "1+ ans", "2+ ans", "10+ ans"])


if __name__ == "__main__":
    unittest.main()
