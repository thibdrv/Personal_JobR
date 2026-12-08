"""What the offer sheet says (window/offer_text.py): the description in paragraphs, the salary compared."""
import unittest

import i18n
from window.offer_text import format_description, heading_lines, salary_comparison


class Description(unittest.TestCase):
    def test_paragraphs_and_bullets(self):
        text = ("We hire a data analyst. Responsibilities: • build reports • work with SQL "
                "Requirements - 2 years • Power BI Benefits: remote work")
        laid_out = format_description(text)
        self.assertEqual(laid_out.split("\n"), [
            "We hire a data analyst.", "", "Responsibilities:", "• build reports", "• work with SQL", "",
            "Requirements - 2 years", "• Power BI", "", "Benefits: remote work"])
        self.assertEqual(heading_lines(laid_out), [3, 7, 10])

    def test_words_inside_a_sentence_are_no_title(self):
        text = "Good communication skills and benefits for the team."
        self.assertEqual(format_description(text), text)
        self.assertEqual(heading_lines(text), [])


class SalaryCompared(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, "fr")
        i18n.set_language("fr")
        self.data = [{"Catégorie": "data", "Salaire": f"{amount} €/mois"} for amount in (1800, 2000, 2200)]

    def test_above_and_below_the_median_of_its_category(self):
        above = salary_comparison({"Catégorie": "data", "Salaire": "2 400 €/mois"}, self.data)
        self.assertIn("2 400 €", above)
        self.assertIn("20 % au-dessus de la médiane", above)
        self.assertIn("2 000 €, 3 offres", above)
        self.assertIn("10 % en dessous", salary_comparison({"Catégorie": "data", "Salaire": "1 800 €/mois"},
                                                           self.data))

    def test_too_few_offers_to_compare(self):
        self.assertIn("trop peu", salary_comparison({"Catégorie": "dev", "Salaire": "2 000 €/mois"}, self.data))

    def test_other_currencies_and_no_salary(self):
        # dollars and pounds in euros, at the rate of the last search, with the amount written (tests/test_zones.py)
        self.assertIn("€ (3 000 $)", salary_comparison({"Salaire": "3 000 $/mois"}, self.data))
        self.assertEqual(salary_comparison({"Salaire": ""}, self.data), "")


if __name__ == "__main__":
    unittest.main()
