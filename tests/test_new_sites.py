"""The sites by category in the Sites tab, the remote offers kept for the USA, and get.it's paid links."""
import unittest

import settings
from sources import REMOTE_SOURCES, SOURCES, US_SOURCES
from sources import companies
from sources.common import Job, Settings, canonical_url, check_online, is_click_link, remote_open_to_you
from sources.remote_boards import _location_ok
from sources.usa_sites import _job

ALLOWED = settings.DEFAULTS["remote_locations"]
GETIT_ITEM = """
    <title><![CDATA[Data Analyst - Remote]]></title>
    <description><![CDATA[
    <p>Genesis10</p>
    <p>Jersey City, NJ</p>
    <p>We are seeking a Data Analyst &amp; reporting lead...</p>
  ]]></description>
    <link>https://click.get.it/j/52128012?sr=sr_abc&amp;sp=1&amp;lc=eyJ2Ijox.sig</link>
    <pubDate>Sun, 06 Dec 2026 22:17:34 GMT</pubDate>
"""


class SiteColumns(unittest.TestCase):
    def test_every_site_is_in_one_column(self):
        placed = [name for names in settings.SITE_GROUPS.values() for name in names]
        self.assertEqual(sorted(placed), sorted(settings.SITE_NAMES), "a site is missing from the columns, or twice")

    def test_every_new_site_can_be_searched(self):
        for name in ("workingnomads", "cryptojobslist", "jobgether", "getit"):
            self.assertIn(name, SOURCES)
            self.assertIn(name, REMOTE_SOURCES)  # not in Cyprus: the city filter skips them
        self.assertIn("getit", US_SOURCES)


class RemoteForTheUSA(unittest.TestCase):
    def test_kept_only_when_asked(self):
        for place in ("USA only", "US only", "United States", "North America", "U.S."):
            with self.subTest(place=place):
                self.assertFalse(_location_ok(place, ALLOWED))
                self.assertTrue(_location_ok(place, ALLOWED, us_remote=True))

    def test_other_places_unchanged(self):
        self.assertTrue(_location_ok("Europe", ALLOWED, us_remote=True))
        self.assertFalse(_location_ok("Canada only", ALLOWED, us_remote=True))
        # "us" inside a word is not the USA
        self.assertFalse(_location_ok("Belarus, Russia", ALLOWED, us_remote=True))
        self.assertTrue(_location_ok("Cyprus", ALLOWED, us_remote=True))


class RemoteZones(unittest.TestCase):
    def test_remote_us_is_for_the_usa(self):
        self.assertFalse(_location_ok("Remote - US", ALLOWED))
        self.assertTrue(_location_ok("Europe, LATAM, the U.S.", ALLOWED))

    def test_a_company_remote_offer_must_be_open_to_you(self):
        for place in ("Remote", "Remote - EMEA", "Fully remote", "Europe (Remote)", "Anywhere"):
            with self.subTest(place=place):
                self.assertTrue(remote_open_to_you(place, ALLOWED, us_remote=False))
        for place in ("Remote (UK)", "Remote Poland", "Taiwan (Remote)", "Remote - USA", "US-Remote"):
            with self.subTest(place=place):
                self.assertFalse(remote_open_to_you(place, ALLOWED, us_remote=False))
        self.assertTrue(remote_open_to_you("Remote - USA", ALLOWED, us_remote=True))
        self.assertTrue(remote_open_to_you("Remote within Canada or United States", ALLOWED, us_remote=True))
        self.assertFalse(remote_open_to_you("Seoul (Remote)", ALLOWED, us_remote=True))  # "eu" is not in "Seoul"


class FollowedCompanies(unittest.TestCase):
    OFFERS = [("Data Analyst", "Limassol, Cyprus"), ("Data Engineer", "Remote - EMEA"),
              ("Data Scientist", "Remote - USA"), ("Analyst", "Remote (UK)"), ("Analyst", "London")]

    def kept(self, remote: bool, us_remote: bool, countries: tuple = ()) -> list[str]:
        jobs = [Job(source="X", title=title, company="X", location=place, url=f"https://x/{n}")
                for n, (title, place) in enumerate(self.OFFERS)]
        original = companies._greenhouse
        companies._greenhouse = lambda session, board, name: [Job(**vars(job)) for job in jobs]
        try:
            found = companies.company_jobs(None, {"name": "X", "platform": "greenhouse", "id": "x", "remote": remote},
                                           Settings(1, 31, ALLOWED, cities=["limassol"], us_remote=us_remote,
                                                    remote_countries=list(countries)))
        finally:
            companies._greenhouse = original
        return [job.location for job in found]

    def test_only_cyprus_without_the_remote_box(self):
        self.assertEqual(self.kept(remote=False, us_remote=True), ["Limassol, Cyprus"])

    def test_remote_offers_open_to_you(self):
        self.assertEqual(self.kept(remote=True, us_remote=False), ["Limassol, Cyprus", "Remote - EMEA"])
        self.assertEqual(self.kept(remote=True, us_remote=True), ["Limassol, Cyprus", "Remote - EMEA", "Remote - USA"])

    def test_remote_offers_for_the_uk_when_ticked(self):
        self.assertEqual(self.kept(remote=True, us_remote=False, countries=("uk",)),
                         ["Limassol, Cyprus", "Remote - EMEA", "Remote (UK)"])  # "London" is not remote

    def test_the_proposed_fintechs_are_well_formed(self):
        for company in settings.FINTECH_COMPANIES:
            self.assertIn(company["platform"], settings.COMPANY_PLATFORMS.values())
            self.assertTrue(company["id"] and company["name"])


class GetIt(unittest.TestCase):
    def test_reads_an_item_of_the_feed(self):
        job = _job(GETIT_ITEM)
        self.assertEqual((job.title, job.company, job.location, job.posted),
                         ("Data Analyst - Remote", "Genesis10", "Jersey City, NJ, USA", "2026-12-06"))
        self.assertIn("Data Analyst & reporting", job.description)
        self.assertEqual(job.url, "https://click.get.it/j/52128012?sr=sr_abc&sp=1&lc=eyJ2Ijox.sig")
        self.assertEqual(job.work_mode, "Télétravail")

    def test_its_paid_links_keep_their_token_and_are_never_opened(self):
        link = _job(GETIT_ITEM).url
        self.assertTrue(is_click_link(link))
        self.assertEqual(canonical_url(link), link)  # without its query the link no longer opens
        self.assertIsNone(check_online(None, link))  # returns before any request (there is no session)
        self.assertFalse(is_click_link("https://www.get.it/jobs/search?query=x"))


if __name__ == "__main__":
    unittest.main()
