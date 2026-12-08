"""Zones of the offers, what a posting says about working for the USA, and salaries in dollars or pounds."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import rates
import zones
from window import stats_view
from window.offer_text import salary_comparison


class Zone(unittest.TestCase):
    def test_cyprus(self):
        self.assertEqual(zones.zone({"Ville": "Limassol, Cyprus", "Site": "LinkedIn"}), zones.CYPRUS)
        self.assertEqual(zones.zone({"Ville": "Λευκωσία", "Site": "Ergodotisi"}), zones.CYPRUS)
        # a site of Cyprus that does not say where, and an offer on site with no place
        self.assertEqual(zones.zone({"Ville": "", "Site": "CyprusJobs.com"}), zones.CYPRUS)
        self.assertEqual(zones.zone({"Ville": "", "Site": "Himalayas", "Mode de travail": "Sur place"}), zones.CYPRUS)

    def test_usa_only(self):
        for place in ("Remote - US", "United States", "New York, NY, USA", "U.S. only", "North America"):
            with self.subTest(place=place):
                self.assertEqual(zones.zone({"Ville": place, "Site": "Himalayas"}), zones.USA)
        self.assertEqual(zones.zone({"Ville": "Austin, TX", "Site": "get.it"}), zones.USA)  # a US site

    def test_open_to_europe_or_the_world(self):
        for place in ("Remote", "Europe", "Worldwide", "EMEA, USA", "Anywhere (US preferred)", "Remote - EU"):
            with self.subTest(place=place):
                self.assertEqual(zones.zone({"Ville": place, "Site": "Himalayas", "Mode de travail": "Télétravail"}),
                                 zones.OPEN)
        self.assertEqual(zones.zone({"Ville": "", "Site": "Working Nomads", "Mode de travail": "Télétravail"}),
                         zones.OPEN)

    def test_the_zone_column_wins_in_the_statistics(self):
        self.assertEqual(stats_view.offer_zone({"Zone": zones.USA, "Ville": "Limassol"}), zones.USA)
        self.assertEqual(stats_view.offer_zone({"Ville": "Limassol"}), zones.CYPRUS)


class UsWarnings(unittest.TestCase):
    def test_citizenship(self):
        for text in ("Must be a US citizen.", "U.S. citizenship required", "Active Secret clearance",
                     "Candidates must be able to obtain a security clearance", "Green card holders only"):
            with self.subTest(text=text):
                self.assertIn("Nationalité américaine exigée", zones.location_warnings(text))

    def test_no_visa(self):
        for text in ("We do not offer visa sponsorship.", "No sponsorship available", "We are unable to sponsor",
                     "Sponsorship is not available for this role", "We can't provide H1B sponsorship"):
            with self.subTest(text=text):
                self.assertIn("Pas de visa proposé", zones.location_warnings(text))

    def test_living_in_the_usa(self):
        for text in ("You must be located in the US.", "Must reside in the United States",
                     "authorized to work in the U.S.", "US-based candidates only", "Open to candidates in the USA"):
            with self.subTest(text=text):
                self.assertIn("Il faut vivre et pouvoir travailler aux USA", zones.location_warnings(text))

    def test_nothing_to_say(self):
        for text in ("", "Remote, worldwide. We sponsor visas for Europe.", "Our customers are in the US.",
                     "We sponsor work permits for the right candidate"):
            with self.subTest(text=text):
                self.assertEqual(zones.location_warnings(text), [])

    def test_badges_most_serious_first(self):
        self.assertEqual(zones.location_warnings("US citizens only, no visa sponsorship, must live in the US"),
                         zones.WARNING_BADGES[:3])

    def test_living_in_the_uk(self):
        for text in ("You must be based in the UK.", "Right to work in the UK is required", "UK residents only",
                     "Applicants must be located in the United Kingdom", "UK-based candidates only"):
            with self.subTest(text=text):
                self.assertEqual(zones.location_warnings(text), ["Il faut vivre et pouvoir travailler au Royaume-Uni"])

    def test_living_in_france(self):
        for text in ("You must be located in France.", "Vous devez résider en France.", "Poste basé en France",
                     "Candidates must be eligible to work in France"):
            with self.subTest(text=text):
                self.assertEqual(zones.location_warnings(text), ["Il faut vivre en France"])

    def test_a_city_or_a_customer_says_nothing(self):
        for text in ("We are based in London", "Our office in Paris", "Clients across France and the UK"):
            with self.subTest(text=text):
                self.assertEqual(zones.location_warnings(text), [])


class FranceAndUk(unittest.TestCase):
    def zone(self, place: str) -> str:
        return zones.zone({"Ville": place, "Site": "Himalayas", "Mode de travail": "Télétravail"})

    def test_only_for_people_living_there(self):
        for place, expected in (("UK Only", zones.UK), ("London, England", zones.UK), ("Remote - France", zones.FRANCE),
                                ("Portugal, France", zones.FRANCE), ("Remote (U.K.)", zones.UK)):
            with self.subTest(place=place):
                self.assertEqual(self.zone(place), expected)

    def test_open_more_widely(self):
        for place in ("Europe, EMEA, United Kingdom", "Worldwide (UK preferred)", "Ukraine", "New South Wales"):
            with self.subTest(place=place):
                self.assertEqual(self.zone(place), zones.OPEN)

    def test_every_country_has_its_names(self):
        for code, country in zones.REMOTE_COUNTRIES.items():
            self.assertIn(country.zone, zones.ZONES)
            self.assertTrue(country.himalayas and country.jobgether and country.words.pattern, code)


class UsHours(unittest.TestCase):
    def test_zones(self):
        self.assertEqual(zones.us_hours("Working hours: 9am-5pm EST"), ("New York", 7))
        self.assertEqual(zones.us_hours("Overlap with Pacific time required"), ("Californie", 10))
        self.assertEqual(zones.us_hours("You'll work CST hours"), ("Chicago", 8))
        self.assertEqual(zones.us_hours("Available during Mountain Time business hours"), ("Denver", 9))

    def test_us_hours_without_a_zone(self):
        self.assertEqual(zones.us_hours("Must work US business hours"), ("", 7))

    def test_no_hours(self):
        for text in ("Founded EST. 1998", "Trading on MT5 and MT4", "et nous cherchons", "Flexible hours, remote",
                     ""):
            with self.subTest(text=text):
                self.assertIsNone(zones.us_hours(text))


class Rates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "rates.json"
        patcher = mock.patch.object(rates, "RATES_FILE", self.file)
        patcher.start()
        self.addCleanup(patcher.stop)
        rates._cache.clear()
        self.addCleanup(rates._cache.clear)

    def test_approximate_rates_until_a_first_search(self):
        self.assertEqual(rates.rates()["USD"], rates.APPROXIMATE["USD"])
        self.assertAlmostEqual(rates.to_euros(1100, "$"), 1000)
        self.assertEqual(rates.to_euros(1500, "€"), 1500)

    def test_saved_rates(self):
        self.file.write_text(json.dumps({"USD": 1.25, "GBP": 0.8, "date": "2026-12-07"}), encoding="utf-8")
        self.assertAlmostEqual(rates.to_euros(2500, "$"), 2000)
        self.assertAlmostEqual(rates.to_euros(800, "£"), 1000)
        self.assertEqual(rates.rates()["date"], "2026-12-07")

    def test_a_broken_file_gives_the_approximate_rates(self):
        self.file.write_text("{not json", encoding="utf-8")
        self.assertEqual(rates.rates()["GBP"], rates.APPROXIMATE["GBP"])

    def test_update_reads_the_bank_file(self):
        xml = (b"<Cube time='2026-12-07'><Cube currency='USD' rate='1.0500'/><Cube currency='JPY' rate='160.1'/>"
               b"<Cube currency='GBP' rate='0.8400'/></Cube>")
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = xml
        with mock.patch("urllib.request.urlopen", return_value=answer):
            self.assertTrue(rates.update())
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")),
                         {"USD": 1.05, "GBP": 0.84, "date": "2026-12-07"})

    def test_update_offline_keeps_the_last_rates(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("offline")):
            self.assertFalse(rates.update())
        self.assertFalse(self.file.exists())

    def test_salaries_in_dollars_and_pounds_count_in_euros(self):
        self.file.write_text(json.dumps({"USD": 1.25, "GBP": 0.8, "date": "2026-12-07"}), encoding="utf-8")
        self.assertEqual(stats_view.salary({"Salaire": "2 000–3 000 $/mois"}), 2000)
        self.assertEqual(stats_view.salary({"Salaire": "4 000 £/mois"}), 5000)
        self.assertEqual(stats_view.salary({"Salaire": "1 500 €/mois"}), 1500)
        self.assertIsNone(stats_view.salary({"Salaire": ""}))
        shown = salary_comparison({"Salaire": "2 000–3 000 $/mois", "Catégorie": "data"}, [])
        self.assertTrue(shown.startswith("≈ 2 000 € (2 000–3 000 $)"), shown)


class ZoneAnswers(unittest.TestCase):
    def test_rows(self):
        applications = [{"Ville": "Limassol", "Statut": "Postulé"}, {"Ville": "Limassol", "Statut": "Entretien"},
                        {"Ville": "Remote - US", "Statut": "Refusé"}, {"Ville": "Remote - US", "Statut": "Postulé"},
                        {"Ville": "Europe", "Mode de travail": "Télétravail", "Statut": "À voir"}]
        rows = {row["name"]: row for row in stats_view.zone_rows(applications)}
        self.assertEqual(list(rows), zones.ZONES)
        self.assertEqual((rows[zones.CYPRUS]["applied"], rows[zones.CYPRUS]["interviews"], rows[zones.CYPRUS]["rate"]),
                         (2, 1, "50 %"))
        self.assertEqual((rows[zones.USA]["applied"], rows[zones.USA]["refused"], rows[zones.USA]["rate"]),
                         (2, 1, "50 %"))
        self.assertEqual((rows[zones.OPEN]["applied"], rows[zones.OPEN]["rate"]), (0, "–"))


if __name__ == "__main__":
    unittest.main()
