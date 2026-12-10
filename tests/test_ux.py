"""The health of the sites (Sites tab), the search box of Results, and the colours of the table's badges."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import retrieve_jobs
from window import cell_badges, site_health
from window.results_tab import fold, parse_search, search_pattern


class SiteHealth(unittest.TestCase):
    def record(self, found=0, kept=0, errors=0, tasks=4, error="", before=0, previous=None):
        return retrieve_jobs.site_health(found, kept, errors, tasks, error, before, previous)

    def test_states(self):
        self.assertEqual(self.record(found=12)["state"], "ok")
        self.assertEqual(self.record()["state"], "empty")  # never gave anything: a small site
        self.assertEqual(self.record(before=30)["state"], "changed")  # gave 30 the time before
        self.assertEqual(self.record(found=5, errors=1)["state"], "partial")
        self.assertEqual(self.record(errors=4, error="HTTP 403")["state"], "down")

    def test_down_remembers_when_it_last_worked(self):
        working = self.record(found=3)
        down = self.record(errors=4, previous=working)
        self.assertEqual(down["last_ok"], working["last_ok"])
        self.assertTrue(working["last_ok"])

    def test_lines(self):
        today = date(2026, 12, 10)
        state, line, tip = site_health.describe({"state": "ok", "found": 12, "date": "2026-12-09T08:00"}, today)
        self.assertEqual((state, line), ("ok", "12 offres lues · hier"))
        state, line, tip = site_health.describe({"state": "down", "errors": 4, "tasks": 4, "error": "HTTP 403",
                                                 "cause": "blocked", "date": "2026-12-07T08:00",
                                                 "last_ok": "2026-12-01T08:00"}, today)
        self.assertEqual((state, line), ("blocked", "bloque l'application · il y a 3 j"))
        self.assertIn("HTTP 403", tip)
        self.assertIn("il y a 9 j", tip)
        self.assertEqual(site_health.describe({"state": "down", "cause": "unavailable"})[:2], ("down", "ne répond pas"))
        self.assertEqual(site_health.describe({"state": "down"})[0], "down")  # recorded before the causes
        self.assertEqual(site_health.describe(None)[0], "never")
        self.assertEqual(site_health.describe({"state": "ok", "found": 1, "date": ""})[1], "1 offre lue")

    def test_summary_and_old_history(self):
        with tempfile.TemporaryDirectory() as folder:
            history = Path(folder) / "history.json"
            history.write_text(json.dumps({  # sites from before "health": their last search without error
                "sites": {"djinni": {"seconds": 3, "found": 40}, "relocate": {"seconds": 2, "found": 0}},
                "health": {"remoteok": {"state": "down", "cause": "blocked", "date": "2026-12-08T10:00"},
                           "jobicy": {"state": "partial", "cause": "code", "date": "2026-12-08T10:00"},
                           "eures": {"state": "changed", "before": 30, "date": "2026-12-08T10:00"},
                           "djinni2": {"state": "down", "cause": "unavailable"}}}), encoding="utf-8")
            records = site_health.load(history)
            self.assertEqual(site_health.load(Path(folder) / "none.json"), {})
        self.assertEqual(records["djinni"]["state"], "ok")
        self.assertEqual(site_health.summary(records, ["djinni", "relocate", "remoteok", "jobicy", "eures", "djinni2",
                                                       "getit"]),
                         {"ok": 2, "fix": 2, "blocked": 1, "down": 1})

    def test_what_to_do(self):
        verdict, line, tip = site_health.describe({"state": "down", "cause": "code", "code": "sources/cyprus_sites.py",
                                                   "error": "KeyError: 'jobs'"})
        self.assertEqual(verdict, "fix")
        self.assertIn("sources/cyprus_sites.py", tip)
        verdict, line, tip = site_health.describe({"state": "changed", "before": 35, "code": "sources/eu.py"})
        self.assertEqual(verdict, "fix")
        self.assertIn("35", tip)

    def test_the_sites_behind_each_count(self):
        records = {"a": {"state": "ok", "found": 3}, "b": {"state": "down", "cause": "blocked"},
                   "c": {"state": "empty"}, "d": {"state": "changed", "before": 4}, "e": {"state": "down"}}
        self.assertEqual(site_health.groups(records, ["e", "d", "c", "b", "a", "never-read"]),
                         {"ok": ["c", "a"], "fix": ["d"], "blocked": ["b"], "down": ["e"]})

    def test_every_verdict_has_colours(self):
        self.assertEqual(set(site_health.COLORS), set(site_health.VERDICTS))


class ErrorCauses(unittest.TestCase):
    def test_causes(self):
        import requests
        cause = retrieve_jobs.error_cause
        self.assertEqual(cause(RuntimeError("remoteok.com did not answer (HTTP 403)")), "blocked")
        self.assertEqual(cause(RuntimeError("x.com : anti-robot check (Cloudflare)")), "blocked")
        self.assertEqual(cause(RuntimeError("x.com did not answer (HTTP 503)")), "unavailable")
        self.assertEqual(cause(RuntimeError("x.com did not answer (Read timed out.)")), "unavailable")
        self.assertEqual(cause(requests.ConnectionError("refused")), "unavailable")
        self.assertEqual(cause(RuntimeError("x.com did not answer (HTTP 404)")), "code")  # its address changed
        self.assertEqual(cause(KeyError("jobs")), "code")
        self.assertEqual(cause(requests.exceptions.JSONDecodeError("Expecting value", "", 0)), "code")
        self.assertEqual(retrieve_jobs.error_text(KeyError("jobs")), "KeyError: 'jobs'")

    def test_warnings_say_what_to_do(self):
        def warning(**record):
            health = {"state": "ok", "cause": "", "error": "", "code": "sources/cyprus_sites.py", "before": 0}
            return retrieve_jobs._site_warning("cyprusjobs", {**health, **record})
        self.assertIn("sources/cyprus_sites.py", warning(state="changed", before=30))
        self.assertIn("sources/cyprus_sites.py", warning(state="down", cause="code", error="KeyError: 'x'"))
        self.assertIn("Décoche", warning(state="down", cause="blocked", error="HTTP 403"))
        self.assertIn("passager", warning(state="down", cause="unavailable"))
        self.assertEqual(warning(state="ok"), "")

    def test_every_site_has_its_file(self):
        import settings
        for name in settings.SITE_NAMES:
            self.assertTrue(retrieve_jobs.source_file(name).startswith("sources/"), name)


class Search(unittest.TestCase):
    def test_words_phrases_and_exclusions(self):
        self.assertEqual(parse_search("Data analyst"), (["data", "analyst"], []))
        self.assertEqual(parse_search('"Data  Analyst" -Senior développeur'), (["data analyst", "developpeur"],
                                                                              ["senior"]))
        self.assertEqual(parse_search('-"night shift" c++'), (["c++"], ["night shift"]))
        self.assertEqual(parse_search("   "), ([], []))

    def test_accents_do_not_count(self):
        self.assertEqual(fold("Développeur Senior"), "developpeur senior")
        self.assertIn(parse_search("developpeur")[0][0], fold("Un Développeur web"))

    def test_lighting_pattern(self):
        import re
        pattern = search_pattern("developpeur web")
        self.assertTrue(re.search(pattern, "Un Développeur   web", re.IGNORECASE))
        self.assertTrue(re.search(search_pattern("c++"), "C++ et Python", re.IGNORECASE))


class Badges(unittest.TestCase):
    def test_colours(self):
        self.assertNotEqual(cell_badges.badge_colors("Zone", "Chypre", False),
                            cell_badges.badge_colors("Zone", "Andorre", False))
        self.assertEqual(len(cell_badges.badge_colors("Contrat", "Stage", True)), 2)
        self.assertIsNone(cell_badges.badge_colors("Contrat", "", False))
        self.assertTrue(cell_badges.badge_colors("Zone", "Mars", False))  # an unknown value: grey, still shown

    def test_score_levels(self):
        best = cell_badges.reference_score(["1", "2", "2", "3", "4", "5", "0", ""] * 5 + ["10"])
        self.assertEqual(best, 5)  # one offer with 10 points does not make the others look low
        self.assertEqual([cell_badges.score_level(score, best) for score in ("0", "", "1", "2", "4", "10")],
                         [None, None, "low", "middle", "high", "high"])

    def test_every_zone_has_its_colour(self):
        import zones
        self.assertEqual(set(cell_badges.COLORS["Zone"]), set(zones.ZONES))
        import settings
        self.assertEqual(set(cell_badges.COLORS["Contrat"]), set(settings.CONTRACTS))
        self.assertEqual(set(cell_badges.COLORS["Mode de travail"]), set(settings.WORK_MODES))


if __name__ == "__main__":
    unittest.main()
