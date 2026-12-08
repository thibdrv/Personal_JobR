"""The numbers behind the Statistics tab (window/stats_view.py): period, weeks, changes, shares, salaries, cities."""
import unittest
from datetime import date

import i18n
import settings
from window.stats_view import (EXPERIENCE_BANDS, MAX_WEEKS, SITE_SOURCES, change_mark, change_text, city,
                               experience_band, in_period, is_company_name, last_days_change, main_city_rows, rising_category,
                               runs_of, salary, salary_bands, share, site_key, site_rows, spread, weekly)

TODAY = date(2026, 12, 4)  # a Friday


def found(*days: str) -> list[dict]:
    return [{"Trouvée le": day} for day in days]


class OffersPage(unittest.TestCase):
    def test_experience_bands(self):
        low, two, three, unstated = EXPERIENCE_BANDS
        self.assertEqual([experience_band(text) for text in ("junior", "0+ ans", "1+ ans", "2+ ans", "3+ ans",
                                                             "5+ ans", "non précisé", "page non lue", "")],
                         [low, low, low, two, three, three, unstated, unstated, unstated])

    def test_company_names_only(self):
        self.assertTrue(is_company_name("DATAOX"))
        self.assertTrue(is_company_name("King's Choice"))
        for odd in ("$$", "$$$$", "to $500", "", "CareerFinders (pour un client)"):
            self.assertFalse(is_company_name(odd), odd)

    def test_every_site_is_known(self):
        """A site added to settings.SITE_NAMES needs its name here, or its offers count as followed companies."""
        self.assertEqual(set(settings.SITE_NAMES) - {"companies"}, set(SITE_SOURCES))
        self.assertEqual(site_key("Relocate.me"), "relocate")
        self.assertEqual(site_key("WeWorkRemotely"), "weworkremotely")
        self.assertEqual(site_key("FxPro"), "companies")  # a followed company

    def test_what_each_site_brings(self):
        offers = [{"Site": "Djinni", "Trouvée le": "2026-12-03"}, {"Site": "Djinni", "Trouvée le": "2026-11-20"},
                  {"Site": "EURES", "Trouvée le": "2026-12-01"}]
        history = {"djinni": {"found": 449, "seconds": 110}, "eures": {"found": 1453, "seconds": 136},
                   "relocate": {"found": 0, "seconds": 4}}
        rows = site_rows(offers, offers, history, ["eures", "relocate", "djinni"])
        self.assertEqual([row["key"] for row in rows], ["djinni", "eures", "relocate"])  # most useful first
        self.assertEqual((rows[0]["kept"], rows[0]["share"], rows[0]["found"], rows[0]["latest"]),
                         (2, "67 %", 449, date(2026, 12, 3)))
        self.assertEqual((rows[2]["kept"], rows[2]["latest"]), (0, None))  # finds nothing: maybe untick it

    def test_rising_category(self):
        offers = ([{"Catégorie": "dev", "Trouvée le": "2026-12-01"}] * 5
                  + [{"Catégorie": "dev", "Trouvée le": "2026-11-15"}]
                  + [{"Catégorie": "data", "Trouvée le": "2026-12-01"}] * 2)
        self.assertEqual(rising_category(offers, TODAY), ("dev", 4))
        self.assertIsNone(rising_category(offers[:2], TODAY))  # +1 or +2 is not news


class MainCities(unittest.TestCase):
    def test_offers_share_and_salaries_of_the_three_cities(self):
        offers = [{"Ville": "Limassol, Cyprus", "Salaire": "1 500–2 500 €/mois"},
                  {"Ville": "Ypsonas", "Salaire": "3 000 €/mois"},
                  {"Ville": "Lemesos", "Salaire": ""},
                  {"Ville": "Strovolos, Lefkosia", "Salaire": "1 800 €/mois"},
                  {"Ville": "Worldwide", "Mode de travail": "Télétravail"}]
        limassol, nicosia, larnaca = main_city_rows(offers)
        self.assertEqual((limassol["name"], limassol["count"], limassol["share"]), ("Limassol", 3, "60 %"))
        self.assertEqual((limassol["mean"], limassol["median"], limassol["with_salary"]), (2500, 2500, 2))
        self.assertEqual((nicosia["count"], nicosia["share"], nicosia["mean"]), (1, "20 %", 1800))
        self.assertEqual((larnaca["count"], larnaca["mean"], larnaca["median"]), (0, None, None))


class SalariesPage(unittest.TestCase):
    def test_bands_of_500(self):
        self.assertEqual(salary_bands([1200, 1450, 1500, 2100]),
                         [(1000, 1500, 2), (1500, 2000, 1), (2000, 2500, 1)])
        self.assertEqual(salary_bands([]), [])

    def test_wide_salaries_in_bands_of_1000(self):
        bands = salary_bands([800, 9000])
        self.assertEqual((bands[0], bands[-1], len(bands)), ((0, 1000, 1), (9000, 10000, 1), 10))

    def test_spread(self):
        self.assertEqual(spread([1600, 2200, 3200]), (1600, 2200, 3200, 3))


class Period(unittest.TestCase):
    def test_only_the_offers_of_the_last_days(self):
        offers = found("2026-12-04", "2026-11-05", "2026-11-04", "", "2026-10-01")
        self.assertEqual(len(in_period(offers, 30, "Trouvée le", TODAY)), 2)  # 5 Nov is the 30th day
        self.assertEqual(len(in_period(offers, None, "Trouvée le", TODAY)), 5)  # everything, even without a date

    def test_last_7_days_compared_with_the_7_before(self):
        offers = found("2026-12-04", "2026-11-28", "2026-11-27", "2026-11-21", "2026-11-20")
        self.assertEqual(last_days_change(offers, TODAY), (2, 2))  # 28 Nov-4 Dec, then 21-27 Nov

    def test_change_in_words(self):
        self.addCleanup(i18n.set_language, "fr")
        i18n.set_language("fr")
        self.assertIn("▲ +4", change_text(6, 2))
        self.assertIn("▼ -2", change_text(1, 3))
        self.assertIn("autant", change_text(3, 3))


class Weeks(unittest.TestCase):
    def test_starts_at_the_first_week_with_offers_with_each_change(self):
        weeks = weekly([date(2026, 11, 18), date(2026, 12, 3), date(2026, 12, 4)], None, TODAY)
        self.assertEqual(weeks, [(date(2026, 11, 16), 1, None),  # nothing before it to compare with
                                 (date(2026, 11, 23), 0, -1), (date(2026, 11, 30), 2, 2)])

    def test_a_period_starts_no_earlier_than_its_first_offers(self):
        weeks = weekly([date(2026, 12, 1)], 91, TODAY)
        self.assertEqual(weeks, [(date(2026, 11, 30), 1, None)])

    def test_short_periods_count_whole_weeks_and_compare_with_the_week_before(self):
        days = [date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 27), date(2026, 12, 1), date(2026, 12, 4)]
        # last week: 28 Nov-4 Dec starts on a Saturday, so it shows the week of 23 Nov whole, and this week
        self.assertEqual(weekly(days, 7, TODAY), [(date(2026, 11, 23), 3, None), (date(2026, 11, 30), 2, -1)])
        self.assertEqual(weekly(days, 3, TODAY), [(date(2026, 11, 30), 2, -1)])  # compared with the week before

    def test_at_most_half_a_year(self):
        weeks = weekly([date(2020, 1, 6), date(2026, 12, 1)], None, TODAY)
        self.assertEqual(len(weeks), MAX_WEEKS)
        self.assertEqual(weeks[-1], (date(2026, 11, 30), 1, 1))

    def test_change_marks(self):
        self.assertEqual([change_mark(n) for n in (12, -5, 0, None)], ["▲ +12", "▼ -5", "=", ""])


class Searches(unittest.TestCase):
    def test_searches_read_from_the_history(self):
        history = {"runs": [{"date": "2026-11-30T09:43", "kept": 39}, {"date": "2026-12-04T10:10", "kept": 89},
                            {"date": "not a date"}, {"kept": 3}]}
        self.assertEqual(runs_of(history), [(date(2026, 11, 30), 39), (date(2026, 12, 4), 89)])
        self.assertEqual(runs_of({}), [])


class Share(unittest.TestCase):
    def test_share_of_the_chart(self):
        self.assertEqual(share(172, 313), "55 %")
        self.assertEqual(share(1, 313), "<1 %")
        self.assertEqual(share(0, 0), "0 %")


class Salary(unittest.TestCase):
    def test_middle_of_the_range_in_euros(self):
        self.assertEqual(salary({"Salaire": "1 500–2 000 €/mois"}), 1750)
        self.assertEqual(salary({"Salaire": "1 200 €/mois"}), 1200)

    def test_no_salary_is_left_out(self):
        # dollars and pounds are converted to euros: see tests/test_zones.py
        self.assertIsNone(salary({"Salaire": "about 2 000/mois"}))
        self.assertIsNone(salary({"Salaire": ""}))
        self.assertIsNone(salary({}))


class City(unittest.TestCase):
    def test_city_from_its_names_and_districts(self):
        self.assertEqual(city({"Ville": "Limassol, Cyprus"}), "Limassol")
        self.assertEqual(city({"Ville": "Cyprus, Ypsonas"}), "Limassol")
        self.assertEqual(city({"Ville": "Strovolos, Lefkosia"}), "Nicosia")
        self.assertEqual(city({"Ville": "Larnaka"}), "Larnaca")

    def test_first_city_named_wins(self):
        self.assertEqual(city({"Ville": "Nicosia, Larnaca"}), "Nicosia")
        self.assertEqual(city({"Ville": "Larnaca, Nicosia"}), "Larnaca")

    def test_offers_without_a_city(self):
        self.assertEqual(city({"Ville": "Worldwide", "Mode de travail": "Télétravail"}), "Télétravail")
        self.assertEqual(city({"Ville": "Cyprus"}), "Chypre, ville non précisée")
        self.assertEqual(city({"Ville": "Athens, Greece"}), "Autres")


if __name__ == "__main__":
    unittest.main()
