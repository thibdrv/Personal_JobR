"""Andorra: its zone, its sites (TreballAndorra's feed, AndorraTools, Turijobs, Workable there), the Catalan and Spanish words of its offers,
the permit badge; and the Information tab that explains it (its parts, its contents, the sites not read)."""
import unittest
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from unittest import mock

import retrieve_jobs
import zones
from experience import contract_type, work_mode
from sources import ANDORRA_SOURCES, SOURCES, andorra, international
from bs4 import BeautifulSoup

from sources import common
from sources.common import Settings, opened_by_person_only
from window import info_tab


def item(title: str, link: str, day: date, place: str = "Andorra la Vella", kind: str = "Contracte Fixe, Jornada "
         "Completa", company: str = "Etalentum Andorra") -> str:
    return f"""<item>
        <title>{title}</title>
        <link>{link}</link>
        <dc:creator><![CDATA[Someone]]></dc:creator>
        <pubDate>{format_datetime(datetime(day.year, day.month, day.day, 16, 19, tzinfo=timezone.utc))}</pubDate>
        <description><![CDATA[Busquem un/a {title}...]]></description>
        <content:encoded><![CDATA[<p>Busquem un/a {title}.</p><p>Comptar amb permís de treball i residència.</p>]]>
        </content:encoded>
        <job_listing:location><![CDATA[{place}]]></job_listing:location>
        <job_listing:job_type><![CDATA[{kind}]]></job_listing:job_type>
        <job_listing:company><![CDATA[{company}]]></job_listing:company>
    </item>"""


def feed(*items: str) -> str:
    return f'<?xml version="1.0"?><rss><channel>{"".join(items)}</channel></rss>'


class Zone(unittest.TestCase):
    def test_places_in_andorra(self):
        for place in ("Andorra la Vella", "Escaldes-Engordany, Andorra", "Remote - Andorra", "Ordino"):
            self.assertEqual(zones.zone({"Ville": place, "Site": "Workable"}), zones.ANDORRA, place)

    def test_treballandorra_is_always_andorra(self):
        self.assertEqual(zones.zone({"Ville": "", "Site": "TreballAndorra"}), zones.ANDORRA)

    def test_open_to_europe_stays_open(self):
        self.assertEqual(zones.zone({"Ville": "Europe, EMEA, Andorra", "Site": "Jobgether",
                                     "Mode de travail": "Télétravail"}), zones.OPEN)

    def test_remote_country(self):
        country = zones.REMOTE_COUNTRIES["andorra"]
        self.assertEqual((country.zone, country.himalayas, country.jobgether), (zones.ANDORRA, "Andorra", "andorra"))
        self.assertFalse(country.words.search("Andover, Massachusetts"))

    def test_permit_badge(self):
        for text in ("Comptar amb permís de treball i residència apte pel càrrec.",
                     "Imprescindible permiso de trabajo.", "You need a work permit for Andorra."):
            self.assertIn("Il faut un permis de travail en Andorre", zones.location_warnings(text), text)
        self.assertEqual(zones.location_warnings("We sponsor work permits."), [])


class LocalWords(unittest.TestCase):
    def test_search_in_catalan_or_spanish(self):
        self.assertTrue(andorra.local_title_matches("Comercial immobiliari", "sales"))
        self.assertTrue(andorra.local_title_matches("Venedors/es Temporada", "sales"))
        self.assertTrue(andorra.local_title_matches("Tècnic/a d'atenció al client", "customer support"))
        self.assertTrue(andorra.local_title_matches("Programador junior", "junior developer"))
        self.assertTrue(andorra.local_title_matches("Sales Manager", "sales"))  # English stays
        self.assertFalse(andorra.local_title_matches("Cuiner/a (Torn Partit)", "sales"))

    def test_job_types_know_them(self):
        types = {"data": ["data", "analytics"], "sales": ["sales", "support", "customer"], "IT": ["IT Support"]}
        self.assertEqual(retrieve_jobs._category("Analista de dades", types), "data")
        self.assertEqual(retrieve_jobs._category("Agent comercial B2B", types), "sales")
        self.assertEqual(retrieve_jobs._category("Tècnic informàtic", types), "IT")
        self.assertEqual(retrieve_jobs._category("Mosso de magatzem", types), "")

    def test_contracts_and_modes(self):
        self.assertEqual(contract_type("Contracte Fixe, Jornada Completa", ""), "Temps plein")
        self.assertEqual(contract_type("Mitja jornada", ""), "Temps partiel")
        self.assertEqual(contract_type("Contracte temporal", ""), "Contrat / freelance")
        self.assertEqual(contract_type("Pràctiques", ""), "Stage")
        self.assertEqual(work_mode("", "Feina 100% presencial"), "Sur place")
        self.assertEqual(work_mode("", "Possibilitat de teletreball"), "Télétravail")


class TreballAndorra(unittest.TestCase):
    def setUp(self):
        andorra._offers = None
        self.addCleanup(setattr, andorra, "_offers", None)

    def read(self, pages: list[str], settings: Settings) -> tuple[list, list]:
        asked = []

        def answer(session, url, params=None, **options):
            asked.append(params)
            return pages[params["paged"] - 1] if params["paged"] <= len(pages) else feed()
        with mock.patch.object(andorra, "fetch", answer):
            return andorra.treballandorra(None, "sales", settings), asked

    def test_reads_the_feed_once_and_matches_the_titles(self):
        today = date.today()
        page = feed(item("Comercial immobiliari", "https://www.treballandorra.com/job/comercial/", today, "Ordino"),
                    item("Cuiner/a", "https://www.treballandorra.com/job/cuiner/", today),
                    item("Venedor/a", "https://www.treballandorra.com/job/venedor/", today, "n/d",
                         "Contracte temporal"))
        jobs, asked = self.read([page], Settings(2, 31, []))
        self.assertEqual([params["feed"] for params in asked], ["job_feed", "job_feed"])  # page 2 is empty
        self.assertEqual([job.title for job in jobs], ["Comercial immobiliari", "Venedor/a"])
        job = jobs[0]
        self.assertEqual((job.source, job.company, job.location, job.contract, job.posted),
                         ("TreballAndorra", "Etalentum Andorra", "Ordino, Andorra", "Temps plein", today.isoformat()))
        self.assertIn("permís de treball", job.description)
        self.assertEqual(jobs[1].location, "Andorra")  # "n/d": not given
        with mock.patch.object(andorra, "fetch", side_effect=AssertionError("read twice")):
            self.assertEqual(len(andorra.treballandorra(None, "comercial", Settings(2, 31, []))), 1)

    def test_stops_at_offers_too_old(self):
        old = date.today() - timedelta(days=60)
        pages = [feed(item("Comercial", f"https://www.treballandorra.com/job/{n}/", old)) for n in range(5)]
        _jobs, asked = self.read(pages, Settings(3, 31, []))
        self.assertEqual(len(asked), 1)

    def test_city_filter_skips_the_andorran_sites(self):
        self.assertEqual(ANDORRA_SOURCES, {"treballandorra", "workableandorra", "andorratools", "turijobs"})
        self.assertTrue(ANDORRA_SOURCES <= set(SOURCES))

    def test_workable_asks_for_andorra(self):
        asked = []

        def answer(session, url, params=None, **options):
            asked.append(params)
            return {"jobs": []}
        with mock.patch.object(international, "fetch", answer):
            andorra.workable_andorra(None, "sales", Settings(1, 31, []))
            international.workable(None, "sales", Settings(1, 31, []))
        self.assertEqual([params["location"] for params in asked], ["Andorra", "Cyprus"])


def tools_row(title: str, link: str, subtitle: str, place: str, when: str, contract: str = "Permanent",
              schedule: str = "Full time") -> str:
    """One row of AndorraTools' list, as its page writes it."""
    return f"""<a class="_jobRow_1o71k_24" href="{link}" target="_blank">
        <div class="_rowInfo_1o71k_79"><h3 class="_rowTitle_1o71k_84">{title}</h3>
        <div class="_rowSubtitle_1o71k_92">{subtitle}</div></div>
        <div class="_rowTags_1o71k_101"><span class="_tagLocation_1o71k_125 _rowTag_1o71k_101">{place}</span>
        <span class="_tagSchedule_1o71k_126 _rowTag_1o71k_101">{schedule}</span>
        <span class="_tagContract_1o71k_130 _rowTag_1o71k_101">{contract}</span></div>
        <div class="_rowRight_1o71k_135"><div class="_rowDate_1o71k_148">{when}</div></div></a>"""


class AndorraTools(unittest.TestCase):
    def setUp(self):
        andorra._andorratools_offers = None

    def tearDown(self):
        andorra._andorratools_offers = None

    def read(self, pages: list[str], settings: Settings):
        asked = []

        def answer(session, url, params=None, **options):
            asked.append(params)
            return pages[len(asked) - 1] if len(asked) <= len(pages) else "<html></html>"
        with mock.patch.object(andorra, "fetch", answer):
            return andorra.andorratools(None, "sales", settings), asked

    def test_reads_a_row(self):
        page = tools_row("Agent comercial", "https://feina.enxampa.ad/enxampa/agent-comercial/", "AFGS · Enxampa Feina",
                         "Encamp", "3 days ago")
        jobs, _asked = self.read([page], Settings(1, 31, []))
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual((job.source, job.title, job.company, job.location, job.contract),
                         ("AndorraTools", "Agent comercial", "AFGS", "Encamp, Andorra", "Temps plein"))
        self.assertEqual(job.posted, (date.today() - timedelta(days=3)).isoformat())

    def test_a_board_alone_is_not_a_company(self):
        row = BeautifulSoup(tools_row("Venedor/a", "https://www.buscofeina.ad/ca/treball/1/venedor", "BuscoFeina",
                                      "Andorra la Vella", "Today", "Temporary", "Part time"), "html.parser").a
        job = andorra.andorratools_job(row)
        self.assertEqual((job.company, job.location, job.posted, job.contract),
                         ("", "Andorra la Vella", date.today().isoformat(), "Temps partiel"))

    def test_treballandorra_offers_come_from_its_feed(self):
        row = BeautifulSoup(tools_row("Comercial", "https://www.treballandorra.com/job/comercial/", "Treball Andorra",
                                      "Ordino", "Today"), "html.parser").a
        self.assertIsNone(andorra.andorratools_job(row))

    def test_stops_at_old_offers(self):
        pages = [tools_row("Comercial", f"https://feina.enxampa.ad/enxampa/{n}/", "Enxampa Feina", "Encamp",
                           "90 days ago") for n in range(5)]
        jobs, asked = self.read(pages, Settings(3, 31, []))
        self.assertEqual((jobs, len(asked)), ([], 1))

    def test_ages(self):
        self.assertEqual([andorra.days_ago(text) for text in ("Today", "Yesterday", "12 days ago", "2 weeks ago",
                                                              "")], [0, 1, 12, 14, None])

    def test_boards_that_forbid_programs_are_never_opened(self):
        self.assertTrue(opened_by_person_only("https://feina.enxampa.ad/enxampa/administratiu-va-12/"))
        self.assertTrue(opened_by_person_only("https://www.buscofeina.ad/ca/treball/609581/cuiner"))
        self.assertTrue(opened_by_person_only("https://click.get.it/abc?token=1"))
        self.assertFalse(opened_by_person_only("https://www.treballandorra.com/job/comercial/"))
        with mock.patch.object(common.time, "sleep") as wait:
            self.assertIsNone(common.check_online(None, "https://feina.enxampa.ad/enxampa/administratiu-va-12/"))
        wait.assert_not_called()


TURIJOBS_PAGE = """<div class="bg-white-50 rounded-lg shadow p-4">
    <span class="text-xs">Destacada</span>
    <span title="RECEPCIONISTA"><a href="https://www.turijobs.com/es-es/oferta-trabajo/canillo/recepcionista/363548">
    <h2>Recepcionista</h2></a></span>
    <span class="text-sm">Sport Hotels Resort &amp; Spa</span>
    <a href="https://www.turijobs.com/es-es/ofertas-trabajo/soldeu"><span class="text-sm">Soldeu, Andorra</span></a>
    <span class="text-xs">Indefinido</span><span class="text-xs">Jornada completa</span>
    <span class="text-xs">Exp: De 2 a 3 años</span><span class="text-xs">Carrera Técnica</span>
  </div>
  <div class="bg-white-50 rounded-lg p-4">
    <span><a href="https://www.turijobs.com/es-es/oferta-trabajo/canillo/socorrista/361515"><h2>Socorrista</h2></a></span>
    <span class="text-sm">Empresa confidencial</span><span class="text-sm">Canillo, Andorra</span>
    <span class="text-xs">Temporal</span><span class="text-xs">Sin experiencia</span>
  </div>"""


class Turijobs(unittest.TestCase):
    def setUp(self):
        andorra._turijobs_offers = None

    def tearDown(self):
        andorra._turijobs_offers = None

    def test_reads_its_cards_once(self):
        asked = []

        def answer(session, url, params=None, **options):
            asked.append(url)
            return TURIJOBS_PAGE
        with mock.patch.object(andorra, "fetch", answer):
            everything = andorra.turijobs(None, "", Settings(5, 31, []))
            self.assertEqual(andorra.turijobs(None, "socorrista", Settings(5, 31, []))[0].title, "Socorrista")
        self.assertEqual(asked, [andorra.TURIJOBS_ANDORRA])  # its first page only, once a run
        first, second = everything
        self.assertEqual((first.source, first.title, first.company, first.location, first.contract, first.experience),
                         ("Turijobs", "Recepcionista", "Sport Hotels Resort & Spa", "Soldeu, Andorra", "Temps plein",
                          "2+ ans"))
        self.assertEqual((second.company, second.contract, second.experience), ("", "Contrat / freelance", "0+ ans"))

    def test_its_experience_is_kept(self):
        job = common.Job("Turijobs", "Recepcionista", "", "Soldeu, Andorra", "https://www.turijobs.com/x",
                         description="Buscamos recepcionista.", experience="2+ ans")
        filters = retrieve_jobs.Filters(max_years=1, languages=[], required_words=[], forbidden_words=[], skills=[],
                                        contracts=set(), work_modes=set(), min_salary=0)
        self.assertEqual(retrieve_jobs._rejection(None, job, filters), "expérience")
        self.assertEqual(job.experience, "2+ ans")


class InformationTab(unittest.TestCase):
    def test_every_heading_is_in_one_part(self):
        headings = [heading for heading, _paragraphs in info_tab.info_sections()]
        in_parts = [heading for _part, sections in info_tab.info_parts() for heading, _paragraphs in sections]
        self.assertEqual(sorted(headings), sorted(in_parts))
        self.assertEqual(len(in_parts), len(set(in_parts)))

    def test_short_names_are_for_real_headings(self):
        french = {heading for _part, headings in info_tab.PARTS for heading in headings}
        self.assertTrue(set(info_tab.SHORT_HEADINGS) <= french)

    def test_the_sites_not_read(self):
        cards = info_tab.refused_columns()
        self.assertEqual(len(cards), 3)
        names = " ".join(line for _title, lines in cards for _mark, line in lines)
        for site in ("Glassdoor", "LinkedIn", "Indeed", "Bazaraki", "Arbeitnow", "BuscoFeina", "InfoJobs", "TotalJobs",
                     "LaPlaça", "AndorraWork", "DevelopmentAid"):
            self.assertIn(site, names)

    def test_andorra_section(self):
        sections = dict(info_tab.info_sections())
        self.assertIn(info_tab.ANDORRA_HEADING, sections)
        self.assertTrue(any(isinstance(paragraph, list) for paragraph in sections[info_tab.ANDORRA_HEADING]))


if __name__ == "__main__":
    unittest.main()
