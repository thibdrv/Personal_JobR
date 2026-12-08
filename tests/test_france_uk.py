"""Remote offers for France and the UK: the filters of the remote boards, Himalayas, Jobgether, and the pages that
don't say their encoding."""
import unittest
from unittest import mock

import settings
from sources import remote_boards
from sources.common import Settings, fetch, in_countries, remote_open_to_you
from sources.remote_boards import _himalayas_place, _jobgether_salary, _location_ok

ALLOWED = settings.DEFAULTS["remote_locations"]


class Filters(unittest.TestCase):
    def test_kept_only_when_ticked(self):
        for place, code in (("UK Only", "uk"), ("Remote - United Kingdom", "uk"), ("London, England", "uk"),
                            ("France", "france"), ("Paris (Remote)", "france"), ("Portugal, France", "france")):
            with self.subTest(place=place):
                self.assertTrue(_location_ok(place, ALLOWED, countries=[code]))
                self.assertFalse(remote_open_to_you(place, ALLOWED, False))
                self.assertTrue(remote_open_to_you(place, ALLOWED, False, [code]))
        # the remote boards already kept a place with "remote" in it (a zone of the settings): not the others
        for place in ("UK Only", "London, England", "France", "Portugal, France"):
            with self.subTest(place=place):
                self.assertFalse(_location_ok(place, ALLOWED))

    def test_one_country_does_not_open_the_other(self):
        self.assertFalse(_location_ok("UK Only", ALLOWED, countries=["france"]))
        self.assertFalse(remote_open_to_you("Remote - France", ALLOWED, False, ["uk"]))

    def test_words_that_only_look_like_them(self):
        for place in ("Ukraine", "New South Wales", "Seoul", "Remote - Germany"):
            with self.subTest(place=place):
                self.assertFalse(in_countries(place, ["uk", "france"]))
        self.assertFalse(in_countries("UK Only", ["unknown"]))  # a code that is no country is ignored


class Himalayas(unittest.TestCase):
    def test_the_countries_searched(self):
        asked = []
        with mock.patch.object(remote_boards, "_himalayas",
                               lambda session, keyword, country, pages: asked.append(country) or []):
            remote_boards.himalayas(None, "data", Settings(1, 31, ALLOWED, us_remote=False))
            self.assertEqual(asked, ["Cyprus"])
            asked.clear()
            remote_boards.himalayas(None, "data", Settings(1, 31, ALLOWED, us_remote=True,
                                                           remote_countries=["france", "uk"]))
            self.assertEqual(asked, ["Cyprus", "United States", "France", "United Kingdom"])

    def test_the_place_shows_your_countries_first(self):
        self.assertEqual(_himalayas_place([]), "Worldwide")
        self.assertEqual(_himalayas_place(["Germany", "Cyprus"]), "Cyprus")
        self.assertEqual(_himalayas_place(["Austria", "Belgium", "Croatia", "Denmark", "Estonia", "France"]),
                         "France, Austria, Belgium, Croatia, Denmark")


class Jobgether(unittest.TestCase):
    PAGE = {"jobs": [
        {"title": "Junior Data Analyst", "company": "Acme", "url": "https://jobgether.com/offer/1-junior-data-analyst",
         "location": "United Kingdom", "remote": "Full Remote", "contractType": "Full time",
         "salaryRange": "36000-48000 GBP", "postedAt": "2026-12-07T10:00:00.000Z"},
        {"title": "Sales Manager", "company": "Other", "url": "https://jobgether.com/offer/2-sales",
         "location": "Europe", "remote": "Full Remote", "contractType": "Full time", "postedAt": "2026-12-06"},
    ], "pagination": {"page": 1, "limit": 25, "hasMore": False}}

    def search(self, settings: Settings) -> tuple[list, list[dict]]:
        asked = []

        def answer(session, url, params=None, **options):
            asked.append(params)
            return self.PAGE
        with mock.patch.object(remote_boards, "fetch", answer):
            return remote_boards.jobgether(None, "data analyst", settings), asked

    def test_reads_its_offers(self):
        jobs, asked = self.search(Settings(3, 31, ALLOWED, us_remote=False, remote_countries=["uk"]))
        self.assertEqual(len(asked), 1)  # no more pages
        self.assertEqual(asked[0]["locations"], "cyprus,united-kingdom")
        self.assertEqual([job.title for job in jobs], ["Junior Data Analyst"])  # the title must fit the search
        job = jobs[0]
        self.assertEqual((job.source, job.company, job.location, job.posted, job.work_mode, job.contract),
                         ("Jobgether", "Acme", "United Kingdom", "2026-12-07", "Télétravail", "Temps plein"))
        self.assertEqual(job.salary, (3000, 4000, "£"))

    def test_the_places_asked(self):
        _jobs, asked = self.search(Settings(1, 31, ALLOWED, us_remote=True, remote_countries=["france", "uk"]))
        self.assertEqual(asked[0]["locations"], "cyprus,united-states,france,united-kingdom")
        _jobs, asked = self.search(Settings(1, 31, ALLOWED, us_remote=False))
        self.assertEqual(asked[0]["locations"], "cyprus")

    def test_salary(self):
        self.assertEqual(_jobgether_salary("125000-200000 USD"), (10417, 16667, "$"))
        self.assertIsNone(_jobgether_salary("500000-600000 INR"))
        self.assertIsNone(_jobgether_salary(""))


class Encoding(unittest.TestCase):
    def answer(self, content_type: str, body: bytes):
        response = mock.MagicMock(status_code=200, content=body, headers={"content-type": content_type})
        response.text = body.decode("latin-1")  # what requests does without a charset
        session = mock.MagicMock()
        session.get.return_value = response
        with mock.patch("time.sleep"):
            return fetch(session, "https://example.com/offer")

    def test_utf8_page_without_charset(self):
        self.assertEqual(self.answer("text/html", "Agent – €1,100".encode()), "Agent – €1,100")

    def test_latin1_page_without_charset(self):
        self.assertEqual(self.answer("text/html", "café".encode("latin-1")), "café")

    def test_charset_given(self):
        self.assertEqual(self.answer("text/html; charset=ISO-8859-1", "café".encode("latin-1")), "café")


if __name__ == "__main__":
    unittest.main()
