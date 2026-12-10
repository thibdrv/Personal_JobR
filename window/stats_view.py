"""The Statistics tab: key figures and charts drawn from the offers in jobs.xlsx, in four sub-tabs, one role each:

- Overview: a sentence that sums up the last days, the key figures of the period, the offers found per week, each
  week with its change from the week before and the number of searches run that week (from .cache/history.json),
  then Limassol, Nicosia and Larnaca side by side: offers, share of all the offers, average and median salary;
- Offers: a sentence to remember, the work modes and the experience asked in one split bar each, the categories
  week by week (a coloured table), how useful each site is (a table), the companies that hire most, the cities;
- Applications: where your applications stand, and their pace;
- Salaries: the range of salaries by category and by city (low ── median ── high, faint when based on few offers),
  the offers by salary band with your minimum salary, the 10 best-paid offers.

A period (1, 2 or 3 weeks, 30 days, 3 months, everything) applies to every chart. A click on a category, a site, a
city, a company, a work mode or a status shows those offers in the Results tab; a double-click on a best-paid offer
opens it. Bars give their number and their share ("172 · 55 %"). Bars are shaded by their value within their
chart, along one gradient: anthracite and red for the low ones, sand orange in the middle, green then light green for
the high ones; parts of a whole (split bars) have one colour each. Standard library only (tkinter canvas).
The salary charts use the offers that give a salary in euros (per month; for a range, its middle).
"""
import json
import math
import re
import statistics
import tkinter as tk
import webbrowser
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

import rates
import results_file
import settings as app_settings
import zones
from i18n import _, value
from window.common import HISTORY_FILE, STATUSES, Scrollable, duration

# The bar gradient, from the lowest value (0) to the highest (1): (position, colour), mixed in between
GRADIENT = [(0.0, "#24262a"), (0.14, "#5c2328"), (0.27, "#a3161e"), (0.4, "#c4593a"), (0.52, "#e0a45c"),
            (0.66, "#979449"), (0.8, "#5a8c30"), (1.0, "#93d38e")]
# Ink (primary, secondary, muted, gridline), tooltip, the key-figure cards (background, border), the gradient, the
# colours of a change (up, down), the tables (heading, row, other row, row under the mouse, empty cell), and the
# faint colour of a salary based on few offers. On the dark surface the gradient starts from a lighter grey, as
# anthracite bars would not show on it.
COLORS = {"light": {"ink": ("#0b0b0b", "#52514e", "#6b6a66", "#e1e0d9"), "tip": "#ffffff",
                    "card": ("#ffffff", "#e1e0d9"), "gradient": GRADIENT, "change": ("#1e7d45", "#b3261e"),
                    "table": ("#efeee9", "#ffffff", "#f7f7f4", "#e4eefb", "#f1f1ee"), "faint": "#b9b8b2"},
          "dark": {"ink": ("#f0efec", "#c3c2b7", "#9a9993", "#2c2c2a"), "tip": "#2b2b2b",
                   "card": ("#262626", "#383835"), "gradient": [(0.0, "#5f6167"), *GRADIENT[1:]],
                   "change": ("#5fcf8a", "#f07a72"),
                   "table": ("#2d2d2b", "#232323", "#282827", "#2c3a4d", "#2a2a29"), "faint": "#5c5c58"}}
# Parts of a whole (work modes, experience): one colour each, grey for "not stated"
PARTS = ["#2a78d6", "#2e9e5b", "#e0a106", "#8e5cc7", "#d1495b", "#2a9d9d"]
NOT_STATED_COLOR = "#8a8a8a"
# The coloured edge of each key-figure card
FIGURE_COLORS = {"offers": "#2a78d6", "last_days": "#2a78d6", "new": "#e0a106", "expired": "#8a8a8a",
                 "median": "#2e9e5b", "with_salary": "#2e9e5b", "applied": "#2a78d6", "interviews": "#2e9e5b",
                 "rate": "#8e5cc7", "to_review": "#e0a106", "above_minimum": "#2e9e5b"}
FONT = "RJText"  # named font of the window: follows the chosen text size
ROW = 24  # height of a table row, in pixels, at the normal text size (more with a bigger text)
# The cities of the salary chart, with the other names and districts the offers use for them
CITIES = {"Nicosia": ["nicosia", "lefkosia", "strovolos", "aglantzia", "engomi", "egkomi", "lakatamia", "latsia"],
          "Limassol": ["limassol", "lemesos", "ypsonas", "germasogeia", "agios athanasios", "mesa geitonia",
                       "polemidia"],
          "Larnaca": ["larnaca", "larnaka", "aradippou", "livadia", "oroklini", "dromolaxia"],
          "Pyla": ["pyla"], "Dali": ["dali", "idalion"], "Paphos": ["paphos", "pafos"],
          "Famagusta": ["famagusta", "ammochostos", "ayia napa", "paralimni"]}
# The name each site writes in the Site column of the offers ("companies": the followed companies, under their name)
SITE_SOURCES = {"ergodotisi": "Ergodotisi", "cyprusjobs": "CyprusJobs", "cypruswork": "CyprusWork",
                "fxcareer": "FxCareer", "kariera": "Kariera", "eures": "EURES", "workable": "Workable",
                "djinni": "Djinni", "relocate": "Relocate.me", "eurotechjobs": "EuroTechJobs", "careerfinders": "CareerFinders",
                "emeraldzebra": "EmeraldZebra", "remoteok": "RemoteOK", "jobicy": "Jobicy", "remotive": "Remotive",
                "weworkremotely": "WeWorkRemotely", "himalayas": "Himalayas", "workingnomads": "WorkingNomads",
                "cryptojobslist": "CryptoJobsList", "jobgether": "Jobgether", "getit": "get.it",
                "treballandorra": "TreballAndorra", "workableandorra": "Workable Andorra",
                "andorratools": "AndorraTools", "turijobs": "Turijobs"}
EXPERIENCE_BANDS = ["0–1 an", "2 ans", "3 ans et plus", "non précisé"]
MAIN_CITIES = ["Limassol", "Nicosia", "Larnaca"]  # the summary under the offers per week
FEW = 3  # a median on fewer offers than this is shown faint: an indication, not a rule

# The periods to choose from: key, name shown, number of days (None: everything)
PERIODS = [("7", "Dernière semaine", 7), ("14", "2 dernières semaines", 14), ("21", "3 dernières semaines", 21),
           ("30", "30 derniers jours", 30), ("90", "3 derniers mois", 91), ("all", "Tout", None)]
MAX_WEEKS = 26  # a weekly chart shows at most half a year
_chosen = {"period": "all", "page": 0}  # kept while the app is open (and in .cache/window.json between uses)

# The sub-tabs, one role each: name, key figures on top, charts (key, columns taken in a 2-column grid, height;
# None for the tables, as high as their lines)
PAGES = [
    ("Vue d'ensemble", ["offers", "last_days", "applied", "median"], [("weeks", 2, 330), ("main_cities", 2, None)]),
    ("Offres", ["offers", "new", "expired"],
     [("modes", 2, 62), ("zones", 2, 62), ("experience", 2, 62), ("category_weeks", 2, None), ("sites_table", 2, None),
      ("companies", 1, 290), ("cities", 1, 290)]),
    ("Candidatures", ["to_review", "applied", "interviews", "rate"], [("statuses", 1, 280), ("applications", 1, 280), ("zone_answers", 2, None)]),
    ("Salaires", ["median", "with_salary", "above_minimum"],
     [("salary_categories", 1, 300), ("salary_cities", 1, 300), ("salary_bands", 2, 240),
      ("best_paid", 2, None)]),
]
APPLIED = ("Postulé", "Entretien", "Refusé")  # statuses that mean you sent an application


# ---- the numbers (no window needed: tested in tests/test_statistics.py) ----

def day_of(offer: dict, column: str) -> date | None:
    try:
        return date.fromisoformat(offer.get(column, "")[:10])
    except ValueError:
        return None


def in_period(offers: list[dict], days: int | None, column: str, today: date) -> list[dict]:
    """The offers whose date in that column is within the last days (all of them when days is None)."""
    if days is None:
        return list(offers)
    first = today - timedelta(days=days - 1)
    return [offer for offer in offers if (day := day_of(offer, column)) and first <= day <= today]


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def weekly(days_found: list[date], period_days: int | None, today: date) -> list[tuple[date, int, int | None]]:
    """(Monday, count, change from the week before) for each week from the first week with something, up to this
    week, at most MAX_WEEKS. Weeks are counted whole, even when the period starts in the middle of one; the change
    is None when there is nothing before to compare with."""
    this_week = monday(today)
    first = monday(min(days_found)) if days_found else this_week  # no empty weeks before the first offers
    if period_days:
        first = max(first, monday(today - timedelta(days=period_days - 1)))
    first = max(first, this_week - timedelta(weeks=MAX_WEEKS - 1))
    counts = Counter(monday(day) for day in days_found)
    oldest = min(counts) if counts else this_week
    weeks = []
    for week in (first + timedelta(weeks=number) for number in range((this_week - first).days // 7 + 1)):
        before = week - timedelta(weeks=1)
        weeks.append((week, counts[week], counts[week] - counts[before] if before >= oldest else None))
    return weeks


def change_mark(change: int | None) -> str:
    """The change under a week: "▲ +12", "▼ -5", "=" (nothing when there is no week before)."""
    if change is None:
        return ""
    return "=" if change == 0 else f"▲ +{change}" if change > 0 else f"▼ {change}"


def runs_of(history: dict) -> list[tuple[date, int]]:
    """(day, new offers kept) of each search finished, from .cache/history.json."""
    runs = []
    for run in history.get("runs", []):
        try:
            runs.append((date.fromisoformat(str(run.get("date", ""))[:10]), int(run.get("kept", 0))))
        except ValueError:
            continue
    return runs


def last_days_change(offers: list[dict], today: date, days: int = 7) -> tuple[int, int]:
    """Offers found in the last days, and in the same number of days before them."""
    recent = len(in_period(offers, days, "Trouvée le", today))
    before = len(in_period(offers, days, "Trouvée le", today - timedelta(days=days)))
    return recent, before


def change_text(recent: int, before: int) -> str:
    """"▲ +4 compared with the 7 days before", "▼ -2 ...", or "as many as the 7 days before"."""
    if recent == before:
        return _("autant que les 7 jours d'avant")
    arrow = f"▲ +{recent - before}" if recent > before else f"▼ -{before - recent}"
    return _("{change} par rapport aux 7 jours d'avant").format(change=arrow)


def share(number: int, total: int) -> str:
    """The share of a bar in its chart: "55 %", "<1 %"."""
    if not total:
        return "0 %"
    percent = 100 * number / total
    return "<1 %" if 0 < percent < 1 else f"{round(percent)} %"


def experience_band(text: str) -> str:
    """The band of the experience an offer asks for: "junior" or "1+ ans" -> "0–1 an", "2+ ans", "3+ ans"..."""
    if text == "junior":
        return EXPERIENCE_BANDS[0]
    match = re.fullmatch(r"(\d+)\+ ans", text or "")
    if not match:
        return EXPERIENCE_BANDS[3]  # not stated, or the page could not be read
    years = int(match.group(1))
    return EXPERIENCE_BANDS[0] if years <= 1 else EXPERIENCE_BANDS[1] if years == 2 else EXPERIENCE_BANDS[2]


def is_company_name(name: str) -> bool:
    """A real company name: letters, not "$$" nor "to $500", not an agency hiding its client."""
    return results_file.looks_like_company(name) and "(pour un client)" not in name


def site_key(site: str) -> str:
    """The settings key of the site an offer comes from ("Relocate.me" -> "relocate"); "companies" for the rest."""
    plain = re.sub(r"[^a-z0-9]", "", site.lower())
    # the longest name first: "Workable Andorra" is not "Workable"
    return next((key for key in sorted(SITE_SOURCES, key=len, reverse=True) if plain.startswith(key)), "companies")


def site_rows(period_offers: list[dict], all_offers: list[dict], history_sites: dict,
              enabled: list[str]) -> list[dict]:
    """How useful each site you search is: offers in the file for the period (and their share), offers found by
    the last search (before your filters), the day of its latest offer kept, how long it took. Most useful first."""
    kept = Counter(site_key(offer.get("Site", "")) for offer in period_offers)
    latest: dict[str, date] = {}
    for offer in all_offers:
        key, day = site_key(offer.get("Site", "")), day_of(offer, "Trouvée le")
        if day and (key not in latest or day > latest[key]):
            latest[key] = day
    total = sum(kept.values())
    rows = [{"key": key, "kept": kept[key], "share": share(kept[key], total),
             "found": history_sites.get(key, {}).get("found"), "latest": latest.get(key),
             "seconds": history_sites.get(key, {}).get("seconds")} for key in enabled]
    return sorted(rows, key=lambda row: (-row["kept"], -(row["found"] or 0)))


def rising_category(offers: list[dict], today: date) -> tuple[str, int] | None:
    """The category that gained the most offers in the last 14 days compared with the 14 before (3 at least)."""
    recent = Counter(offer.get("Catégorie", "") for offer in in_period(offers, 14, "Trouvée le", today))
    before = Counter(offer.get("Catégorie", "") for offer in
                     in_period(offers, 14, "Trouvée le", today - timedelta(days=14)))
    gains = [(recent[name] - before[name], name) for name in recent if name]
    gain, name = max(gains, default=(0, ""))
    return (name, gain) if gain >= 3 else None


def salary_bands(amounts: list[int]) -> list[tuple[int, int, int]]:
    """(low, high, offers) for bands of 500 € (1 000 € when they would be too many)."""
    if not amounts:
        return []
    step = 500 if (max(amounts) - min(amounts)) / 500 <= 12 else 1000
    start, end = min(amounts) // step * step, (max(amounts) // step + 1) * step
    return [(low, low + step, sum(1 for amount in amounts if low <= amount < low + step))
            for low in range(start, end, step)]


def offer_zone(offer: dict) -> str:
    """Chypre, Europe / monde or États-Unis (see zones.py); the Zone column when the offer has it."""
    return offer.get("Zone") or zones.zone(offer)


def zone_rows(applications: list[dict]) -> list[dict]:
    """For each zone: the applications sent there, the interviews and refusals they got, and the response rate."""
    rows = []
    for name in zones.ZONES:
        statuses = Counter(offer.get("Statut", "") for offer in applications if offer_zone(offer) == name)
        applied = sum(statuses[status] for status in APPLIED)
        answers = statuses["Entretien"] + statuses["Refusé"]
        rows.append({"name": name, "applied": applied, "interviews": statuses["Entretien"],
                     "refused": statuses["Refusé"], "rate": f"{round(100 * answers / applied)} %" if applied else "–"})
    return rows


def main_city_rows(offers: list[dict]) -> list[dict]:
    """For Limassol, Nicosia and Larnaca: their offers, their share of all the offers given, and the average and
    median of the salaries in euros of those offers (None without any)."""
    rows = []
    for name in MAIN_CITIES:
        mine = [offer for offer in offers if city(offer) == name]
        pay = [amount for offer in mine if (amount := salary(offer))]
        rows.append({"name": name, "count": len(mine), "share": share(len(mine), len(offers)),
                     "mean": round(statistics.mean(pay)) if pay else None,
                     "median": round(statistics.median(pay)) if pay else None, "with_salary": len(pay)})
    return rows


def spread(amounts: list[int]) -> tuple[int, int, int, int]:
    """(lowest, median, highest, number of offers) of some salaries."""
    return min(amounts), round(statistics.median(amounts)), max(amounts), len(amounts)


class StatsView:
    def __init__(self, parent: ttk.Frame, pick=None):
        self.pick = pick  # pick(column, value shown): the Results tab with only those offers
        self.all_offers: list[dict] = []
        self.offers: list[dict] = []  # those found in the chosen period
        self.applications: list[dict] = []  # those whose status was set in the chosen period
        self.runs: list[tuple[date, int]] = []  # the searches finished: (day, new offers)
        self.history_sites: dict = {}
        self.settings: dict = {}
        self.theme = "light"
        self.background = "#fafafa"
        line = tkfont.nametofont(FONT).metrics("linespace")
        self.row = max(ROW, line + 8)  # a table line, at the chosen text size
        table_heights = {"main_cities": self.row * (len(MAIN_CITIES) + 1) + 2 * line + 10,
                         "zone_answers": self.row * (len(zones.ZONES) + 1) + 2 * line + 10,
                         "category_weeks": self.row * 9 + 6,
                         "sites_table": self.row * (len(app_settings.SITE_NAMES) + 1) + 3 * line + 12,
                         "best_paid": self.row * 11 + 2 * line + 8}
        top = ttk.Frame(parent)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text=_("Période :")).pack(side="left")
        names = {key: _(name) for key, name, _days in PERIODS}
        self.period = tk.StringVar(value=names[_chosen["period"]])
        choice = ttk.Combobox(top, textvariable=self.period, state="readonly", width=18, values=list(names.values()))
        choice.pack(side="left", padx=(6, 0))
        choice.bind("<<ComboboxSelected>>", lambda e: self._period_chosen(names))
        self.report_button = ttk.Button(top, text=_("Exporter en PDF"), command=self.export_report)
        self.report_button.pack(side="left", padx=(16, 0))
        self.report_status = ttk.Label(top, style="Hint.TLabel")
        self.report_status.pack(side="left", padx=(8, 0))
        ttk.Label(top, text=_("élevée"), style="Hint.TLabel").pack(side="right")
        self.legend = tk.Canvas(top, width=180, height=12, highlightthickness=0, borderwidth=0)
        self.legend.pack(side="right", padx=4)
        ttk.Label(top, text=_("faible"), style="Hint.TLabel").pack(side="right")
        ttk.Label(top, text=_("Couleur des barres :"), style="Hint.TLabel").pack(side="right", padx=(0, 8))
        self.pages = ttk.Notebook(parent)
        self.pages.pack(fill="both", expand=True)
        self.scrolling: list[Scrollable] = []
        self.sentences: dict[int, ttk.Label] = {}  # the sentence on top of the overview and of Offers
        self.tiles: list[tuple[ttk.Frame, list[str]]] = []
        self.charts: list[tuple[str, ttk.Label, tk.Canvas]] = []
        self.drawn: dict[tk.Canvas, tuple[int, int]] = {}  # size each chart was drawn at; missing = to draw
        self.waiting: dict[tk.Canvas, str] = {}  # charts to draw again once a resize is over
        for number, (name, tiles, charts) in enumerate(PAGES):
            frame = Scrollable(self.pages)  # the sub-tabs scroll when their charts don't fit
            self.scrolling.append(frame)
            self.pages.add(frame, text=_(name))
            page = frame.inner
            page.configure(padding=(4, 8, 4, 4))
            if number in (0, 1):
                sentence = ttk.Label(page, font="RJBold", wraplength=900, justify="left")
                sentence.pack(fill="x", padx=4, pady=(0, 8))
                sentence.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(300, e.width - 8)))
                self.sentences[number] = sentence
            if tiles:
                row = ttk.Frame(page)
                row.pack(fill="x", pady=(0, 6))
                self.tiles.append((row, tiles))
            grid = ttk.Frame(page)
            grid.pack(fill="x")
            grid.columnconfigure((0, 1), weight=1, uniform="charts")
            column = line = 0
            for key, span, height in charts:
                if column + span > 2:
                    column, line = 0, line + 1
                box = ttk.Frame(grid)
                box.grid(row=line, column=column, columnspan=span, sticky="nsew", padx=6, pady=6)
                title = ttk.Label(box, font="RJSection")
                title.pack(anchor="w")
                canvas = tk.Canvas(box, height=height or table_heights[key], highlightthickness=0, borderwidth=0)
                canvas.pack(fill="x", pady=(4, 0))
                chart = (key, title, canvas)
                canvas.bind("<Configure>", lambda e, c=chart: self._resized(c))
                canvas.bind("<Map>", lambda e, c=chart: self._resized(c))  # a sub-tab shown
                self.charts.append(chart)
                column += span
        if 0 <= _chosen.get("page", 0) < len(PAGES):
            self.pages.select(_chosen["page"])
        self.pages.bind("<<NotebookTabChanged>>",
                        lambda e: _chosen.__setitem__("page", self.pages.index("current")), add="+")

    @property
    def summary(self) -> ttk.Label | None:
        return self.sentences.get(0)

    def export_report(self) -> None:
        """The statistics of the period as a PDF in results/ (rapport_2026-12-04_11-30.pdf), opened once made.
        Edge or Chrome makes it in the background; without them the page opens in the browser, to print as PDF."""
        import tempfile
        import threading

        import desktop
        import results_file
        from window import report
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            history = {}
        moment = datetime.now()
        try:
            page_text = report.build(self.all_offers, history if isinstance(history, dict) else {}, self.settings,
                                     _chosen["period"], moment.date())
            results_file.RESULTS.mkdir(exist_ok=True)
            handle, name = tempfile.mkstemp(suffix=".html")
            with open(handle, "w", encoding="utf-8") as file:
                file.write(page_text)
        except OSError as error:
            self.report_status.configure(text=_("Le rapport n'a pas pu être créé ({error}).").format(error=error))
            return
        page = Path(name)
        pdf = results_file.RESULTS / f"rapport_{moment:%Y-%m-%d_%H-%M}.pdf"
        self.report_button.configure(state="disabled")
        self.report_status.configure(text=_("Création du rapport…"))
        made = {}
        worker = threading.Thread(target=lambda: made.setdefault("pdf", report.to_pdf(page, pdf)), daemon=True)
        worker.start()

        def done() -> None:
            if worker.is_alive():
                self.legend.after(200, done)
                return
            self.report_button.configure(state="normal")
            if made.get("pdf"):
                self.report_status.configure(text=_("Rapport enregistré : {file}").format(file=f"results/{pdf.name}"))
                desktop.open_file(pdf)
            else:  # no Edge nor Chrome: the page itself, to print as a PDF from the browser
                kept = pdf.with_suffix(".html")
                try:
                    kept.write_text(page.read_text(encoding="utf-8"), encoding="utf-8")
                    desktop.open_file(kept)
                    self.report_status.configure(text=_("Le rapport s'ouvre dans ton navigateur : enregistre-le en "
                                                        "PDF avec Ctrl+P."))
                except OSError as error:
                    self.report_status.configure(text=_("Le rapport n'a pas pu être créé ({error}).").format(
                        error=error))
            page.unlink(missing_ok=True)
        self.legend.after(200, done)

    def _period_days(self) -> int | None:
        return next(days for key, _name, days in PERIODS if key == _chosen["period"])

    def _period_chosen(self, names: dict[str, str]) -> None:
        _chosen["period"] = next(key for key, name in names.items() if name == self.period.get())
        self.show(self.all_offers, self.theme, self.background)

    def show(self, offers: list[dict], theme: str, background: str) -> None:
        self.all_offers, self.theme, self.background = offers, theme, background
        today = date.today()
        days = self._period_days()
        self.offers = in_period(offers, days, "Trouvée le", today)
        try:
            history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            history = {}
        self.runs, self.history_sites = runs_of(history), history.get("sites", {}) if isinstance(history, dict) else {}
        try:
            self.settings = app_settings.load()
        except Exception:  # noqa: BLE001 - the statistics show without the settings
            self.settings = {}
        self.applications = [offer for offer in in_period(offers, days, "Statut modifié le", today)
                             if offer.get("Statut")] if days else [offer for offer in offers if offer.get("Statut")]
        for frame in self.scrolling:
            frame.canvas.configure(background=background)
        self._draw_legend()
        figures = self._figures(today)
        self.sentences[0].configure(text=self._summary(figures))
        self.sentences[1].configure(text=self._offers_sentence(today))
        for row, keys in self.tiles:
            self._draw_tiles(row, [(*figures[key], FIGURE_COLORS[key]) for key in keys])
        self.drawn.clear()  # every chart is to draw again; those of the other sub-tabs when they are shown
        for chart in self.charts:
            if chart[2].winfo_ismapped():
                self._draw(*chart)

    def _resized(self, chart: tuple) -> None:
        """A chart shown or resized. Drawn at once the first time (no blank chart); when the window is being
        resized, only once the size stops changing for a moment, not at every pixel."""
        canvas = chart[2]
        size = (canvas.winfo_width(), canvas.winfo_height())
        if not canvas.winfo_ismapped() or self.drawn.get(canvas) == size:
            return
        if canvas in self.waiting:
            canvas.after_cancel(self.waiting.pop(canvas))
        if canvas not in self.drawn:
            self._draw(*chart)
            return

        def draw() -> None:
            self.waiting.pop(canvas, None)
            self._draw(*chart)
        self.waiting[canvas] = canvas.after(150, draw)

    # ---- the key figures and the sentences ----

    def _minimum(self) -> int:
        try:
            return int(self.settings.get("min_salary") or 0)
        except (TypeError, ValueError):
            return 0

    def _figures(self, today: date) -> dict[str, tuple]:
        """Each key figure: (number, what it counts, a change or "", whether the change is good, bad or neither)."""
        statuses = Counter(offer.get("Statut", "") for offer in self.applications)
        applied = sum(statuses[status] for status in APPLIED)
        answers = statuses["Entretien"] + statuses["Refusé"]
        pay = [amount for offer in self.offers if (amount := salary(offer))]
        recent, before = last_days_change(self.all_offers, today)
        trend = 0 if recent == before else 1 if recent > before else -1
        to_review = sum(1 for offer in self.all_offers if offer.get("Statut") == "À voir")  # what is left to do
        minimum = self._minimum()
        above = (share(sum(1 for amount in pay if amount >= minimum), len(pay)) if pay and minimum else "–",
                 _("des offres payent au moins ton minimum ({amount} €)").format(amount=self._euros(minimum))
                 if minimum else _("règle ton salaire minimum dans « Autres filtres » pour voir la part au-dessus"),
                 "", 0)
        return {
            "offers": (len(self.offers), _("offres trouvées sur la période"), "", 0),
            "last_days": (recent, _("trouvées ces 7 derniers jours"), change_text(recent, before), trend),
            "new": (sum(1 for offer in self.all_offers if offer.get("_new")), _("nouvelles à la dernière recherche"),
                    "", 0),
            "expired": (sum(1 for offer in self.offers if offer.get("En ligne") == "expirée"), _("offres expirées"),
                        "", 0),
            "median": (self._euros(statistics.median(pay)) if pay else "–", _("salaire médian (€ brut / mois)"),
                       "", 0),
            "with_salary": (len(pay), _("offres avec un salaire"), "", 0),
            "above_minimum": above,
            "applied": (applied, _("candidatures envoyées"), "", 0),
            "interviews": (statuses["Entretien"], _("entretiens"), "", 0),
            "rate": (f"{round(100 * answers / applied)} %" if applied else "–", _("taux de réponse"), "", 0),
            "to_review": (to_review, _("offres à voir"), "", 0),
        }

    @staticmethod
    def _summary(figures: dict[str, tuple]) -> str:
        """The overview in one sentence: the last days, the applications of the period, what is left to look at."""
        recent, _caption, change, _trend = figures["last_days"]
        parts = [_("Ces 7 derniers jours : {count} offre(s) trouvée(s)").format(count=recent) + f" ({change})",
                 _("sur la période : {applied} candidature(s) envoyée(s), {interviews} entretien(s)").format(
                     applied=figures["applied"][0], interviews=figures["interviews"][0])]
        if figures["to_review"][0]:
            parts.append(_("{count} offre(s) à voir").format(count=figures["to_review"][0]))
        return "   ·   ".join(parts)

    def _offers_sentence(self, today: date) -> str:
        """What to remember from the offers of the period: the site that brings most, the share of remote work,
        the category that grows."""
        if not self.offers:
            return ""
        parts = []
        sites = Counter(offer.get("Site", "") for offer in self.offers if offer.get("Site"))
        if sites:
            site, count = sites.most_common(1)[0]
            parts.append(_("{site} apporte {share} des offres").format(site=site, share=share(count, len(self.offers))))
        remote = sum(1 for offer in self.offers if offer.get("Mode de travail") == "Télétravail")
        parts.append(_("{share} en télétravail").format(share=share(remote, len(self.offers))))
        rising = rising_category(self.all_offers, today)
        if rising:
            parts.append(_("{category} : {change} offres en 2 semaines").format(category=value(rising[0]),
                                                                              change=f"+{rising[1]}"))
        return "   ·   ".join(parts)

    def _draw_tiles(self, row: ttk.Frame, tiles: list[tuple]) -> None:
        """One card per key figure: a coloured edge, the number, what it counts, and its change if it has one."""
        for child in row.winfo_children():
            child.destroy()
        colors = COLORS[self.theme]
        background, border = colors["card"]
        up, down = colors["change"]
        for column, (number, caption, change, trend, color) in enumerate(tiles):
            row.columnconfigure(column, weight=1, uniform="tiles")
            card = tk.Frame(row, background=background, highlightthickness=1, highlightbackground=border)
            card.grid(row=0, column=column, sticky="nsew", padx=4)
            tk.Frame(card, background=color, width=5).pack(side="left", fill="y")
            inside = tk.Frame(card, background=background, padx=10, pady=6)
            inside.pack(side="left", fill="both", expand=True)
            tk.Label(inside, text=str(number), font="RJNumber", background=background,
                     foreground=colors["ink"][0]).pack(anchor="w")
            tk.Label(inside, text=caption, font="RJText", background=background, foreground=colors["ink"][1],
                     wraplength=200, justify="left").pack(anchor="w")
            if change:
                tk.Label(inside, text=change, font="RJText", background=background, wraplength=200, justify="left",
                         foreground=up if trend > 0 else down if trend < 0 else colors["ink"][2]).pack(anchor="w")

    # ---- the charts ----

    def _shade(self, number: float, highest: float) -> str:
        """The colour of a bar, from its share of the highest one of its chart, along the gradient
        (so nearly equal values get nearly the same colour)."""
        stops = COLORS[self.theme]["gradient"]
        ratio = max(0.0, min(1.0, number / highest)) if highest > 0 else 1.0
        for (start, first), (end, last) in zip(stops, stops[1:]):
            if ratio <= end:
                return _mix(first, last, (ratio - start) / (end - start))
        return stops[-1][1]

    def _draw_legend(self) -> None:
        self.legend.configure(background=self.background)
        self.legend.delete("all")
        steps = 90
        for step in range(steps):
            x = 180 * step / steps
            self.legend.create_rectangle(x, 0, x + 180 / steps + 1, 12, width=0,
                                         fill=self._shade(step, steps - 1))

    def _draw(self, key: str, title: ttk.Label, canvas: tk.Canvas) -> None:
        self.drawn[canvas] = (canvas.winfo_width(), canvas.winfo_height())
        canvas.configure(background=self.background)
        canvas.delete("all")
        no_offer = _("Pas encore d'offre sur cette période : lance une recherche avec le bouton vert en bas, ou "
                     "choisis une période plus longue.")
        no_application = _("Pas encore de candidature sur cette période : choisis un statut pour une offre dans "
                           "l'onglet Résultats (menu Statut).")
        no_salary = _("Aucune offre de cette période n'indique de salaire.")
        today, days = date.today(), self._period_days()
        unstated = value("non précisé")
        if key == "weeks":
            title.configure(text=_("Offres trouvées par semaine"))
            found = [day for offer in self.all_offers if (day := day_of(offer, "Trouvée le"))]
            # Under each week: the searches run then. Nothing before the first one kept in the history (it kept
            # only the last 20 before): there were searches, they are just not known
            searches = Counter(monday(day) for day, _new in self.runs)
            known = min(searches) if searches else monday(today) + timedelta(weeks=1)
            self._columns(canvas, weekly(found, days, today) if found else [], no_offer, today,
                          lambda week: _("{count} recherche(s)").format(count=searches[week]) if week >= known else "")
        elif key == "main_cities":
            title.configure(text=_("Limassol, Nicosie et Larnaca"))
            self._main_cities(canvas)
        elif key == "applications":
            title.configure(text=_("Candidatures par semaine (date du statut)"))
            sent = [day for offer in self.all_offers if offer.get("Statut") in APPLIED
                    and (day := day_of(offer, "Statut modifié le"))]
            self._columns(canvas, weekly(sent, days, today) if sent else [], no_application, today)
        elif key == "statuses":
            title.configure(text=_("Tes candidatures (statuts)"))
            counts = Counter(offer.get("Statut", "") for offer in self.applications)
            self._rows(canvas, [(value(status), counts[status]) for status in STATUSES], no_application, shares=True,
                       pick=lambda name: ("Statut", name))
        elif key == "modes":
            title.configure(text=_("Mode de travail"))
            counts = Counter(value(offer.get("Mode de travail", "")) or unstated for offer in self.offers)
            self._split(canvas, counts, no_offer, pick=lambda name: ("Mode de travail", name))
        elif key == "zones":
            title.configure(text=_("Zone des offres"))
            counts = Counter(value(offer_zone(offer)) for offer in self.offers)
            self._split(canvas, counts, no_offer, order=[value(name) for name in zones.ZONES],
                        pick=lambda name: ("Zone", name))
        elif key == "zone_answers":
            title.configure(text=_("Réponses par zone"))
            self._zone_table(canvas)
        elif key == "experience":
            title.configure(text=_("Expérience demandée"))
            counts = Counter(_(experience_band(offer.get("Expérience", ""))) for offer in self.offers)
            self._split(canvas, counts, no_offer, order=[_(band) for band in EXPERIENCE_BANDS])
        elif key == "category_weeks":
            title.configure(text=_("Catégories semaine par semaine"))
            self._heatmap(canvas, no_offer, today, days)
        elif key == "sites_table":
            title.configure(text=_("Ce que chaque site t'apporte"))
            self._sites_table(canvas)
        elif key == "companies":
            title.configure(text=_("Entreprises qui recrutent le plus"))
            counts = Counter(offer.get("Entreprise", "").strip() for offer in self.offers
                             if is_company_name(offer.get("Entreprise", "")))
            self._rows(canvas, counts.most_common(10), no_offer, shares=False, pick=lambda name: ("", name))
        elif key == "cities":
            title.configure(text=_("Offres par ville"))
            self._rows(canvas, self._top(city), no_offer, shares=True,
                       pick=lambda name: None if name in (_("Autres"), _("Chypre, ville non précisée")) else ("", name))
        elif key == "salary_categories":
            title.configure(text=_("Salaires par catégorie (€ brut / mois)"))
            self._ranges(canvas, lambda offer: value(offer.get("Catégorie", "")) or "?", no_salary,
                         pick=lambda name: ("Catégorie", name))
        elif key == "salary_cities":
            title.configure(text=_("Salaires par ville (€ brut / mois)"))
            self._ranges(canvas, city, no_salary,
                         pick=lambda name: None if name in (_("Autres"), _("Chypre, ville non précisée")) else ("", name))
        elif key == "salary_bands":
            title.configure(text=_("Offres par tranche de salaire"))
            self._bands(canvas, [amount for offer in self.offers if (amount := salary(offer))], no_salary)
        else:
            title.configure(text=_("Les 10 offres les mieux payées"))
            self._best_paid(canvas, no_salary)

    def _top(self, group) -> list[tuple[str, int]]:
        """The 7 biggest groups, then all the others together."""
        counts = Counter(group(offer) or value("non précisé") for offer in self.offers)
        top = counts.most_common(7)
        rest = sum(counts.values()) - sum(count for _name, count in top)
        return top + ([(_("Autres"), rest)] if rest else [])

    @staticmethod
    def _euros(amount: float) -> str:
        return f"{round(amount):,}".replace(",", " ")

    # ---- drawing helpers ----

    def _empty(self, canvas: tk.Canvas, text: str) -> None:
        """What to do to see something here, in the middle of the empty chart."""
        width, height = max(canvas.winfo_width(), 200), max(canvas.winfo_height(), 40)
        canvas.create_text(width / 2, height / 2, text=text, fill=COLORS[self.theme]["ink"][2], font=FONT,
                           width=min(width - 40, 460), justify="center")

    def _clickable(self, canvas: tk.Canvas, items: list[int], target) -> bool:
        """A click on these items shows their offers in the Results tab (target: (column, value) or None)."""
        if not target or not self.pick:
            return False
        column, shown = target
        for item in items:
            canvas.tag_bind(item, "<Button-1>", lambda e: self.pick(column, shown), add="+")
            canvas.tag_bind(item, "<Enter>", lambda e: canvas.configure(cursor="hand2"), add="+")
            canvas.tag_bind(item, "<Leave>", lambda e: canvas.configure(cursor=""), add="+")
        return True

    def _columns(self, canvas: tk.Canvas, weeks: list[tuple[date, int, int | None]], empty: str, today: date,
                 note=None) -> None:
        """One column per week, with its number on top; under it its date, its change from the week before
        (green up, red down) and, with note, one more line note(week) (the searches of that week), as many as
        there is room for."""
        colors = COLORS[self.theme]
        primary, _secondary, muted, grid = colors["ink"]
        up, down = colors["change"]
        if not any(count for _week, count, _change in weeks):
            self._empty(canvas, empty)
            return
        width, height = max(canvas.winfo_width(), 200), max(canvas.winfo_height(), 120)
        font = tkfont.nametofont(FONT)
        line = font.metrics("linespace")
        lines_under = 3 if note else 2
        top, bottom, left = line + 6, height - lines_under * line - 8, 8
        highest = max(count for _week, count, _change in weeks)
        slot = (width - 2 * left) / len(weeks)
        widest = max([font.measure("▼ -000")] + [font.measure(note(week)) for week, _count, _change in weeks
                                                if note])
        every = max(1, math.ceil((widest + 10) / slot))  # labels that don't overlap
        canvas.create_line(left, bottom, width - left, bottom, fill=grid)
        this_week = monday(today)
        for index, (week, count, change) in enumerate(weeks):
            x0 = left + index * slot + slot * 0.18
            x1 = left + (index + 1) * slot - slot * 0.18
            middle = (x0 + x1) / 2
            label = f"{week.day:02d}/{week.month:02d}"
            if (len(weeks) - 1 - index) % every == 0:  # the latest week always has its date and change
                canvas.create_text(middle, bottom + line / 2 + 4, text=label, fill=muted, font=FONT)
                mark = change_mark(change)
                canvas.create_text(middle, bottom + line * 1.5 + 5, text=mark, font=FONT,
                                   fill=up if mark.startswith("▲") else down if mark.startswith("▼") else muted)
                if note:
                    canvas.create_text(middle, bottom + line * 2.5 + 6, text=note(week), fill=muted, font=FONT)
            if not count:
                continue
            y0 = bottom - (bottom - top) * count / highest
            bar = canvas.create_rectangle(x0, y0, x1, bottom, fill=self._shade(count, highest), width=0)
            if font.measure(str(count)) <= slot:
                canvas.create_text(middle, y0 - line / 2 - 2, text=str(count), fill=primary, font=FONT)
            tip = _("Semaine du {date}").format(date=label) + f" : {count}"
            if change is not None:
                tip += " (" + (_("autant que la semaine d'avant") if change == 0 else
                               _("{change} par rapport à la semaine d'avant").format(change=change_mark(change))) + ")"
            if note and note(week):
                tip += " · " + note(week)
            if week == this_week:
                tip += " · " + _("semaine en cours")
            self._tooltip(canvas, bar, tip)

    def _rows(self, canvas: tk.Canvas, items: list[tuple], empty: str, shares: bool = False, pick=None) -> None:
        """Horizontal bars: (name, number), or (name, number, text at the end of the bar, tooltip).
        With shares, each bar also gives its share of the chart: "172 · 55 %". pick(name) -> (column, value)
        makes the bar and its name show those offers in Results when clicked."""
        colors = COLORS[self.theme]
        primary, secondary, _muted, _grid = colors["ink"]
        if not items or not any(item[1] for item in items):
            self._empty(canvas, empty)
            return
        width, height = max(canvas.winfo_width(), 200), max(canvas.winfo_height(), 100)
        font = tkfont.nametofont(FONT)
        total = sum(item[1] for item in items)
        ends = [item[2] if len(item) > 2 else f"{item[1]} · {share(item[1], total)}" if shares else str(item[1])
                for item in items]
        label_width = min(int(width * 0.42), max(font.measure(item[0]) for item in items) + 16)
        names = [_fit(font, item[0], label_width - 14) for item in items]  # whole, unless really too long
        number_width = max(font.measure(end) for end in ends) + 12
        highest = max(item[1] for item in items)
        row = min(font.metrics("linespace") + 10, (height - 4) / len(items))
        for index, (item, shown, end) in enumerate(zip(items, names, ends)):
            name, number = item[0], item[1]
            y = 2 + index * row
            middle = y + row / 2
            label = canvas.create_text(label_width - 8, middle, text=shown, anchor="e", fill=secondary, font=FONT)
            length = (width - label_width - number_width) * number / highest
            bar = canvas.create_rectangle(label_width, y + row * 0.2, label_width + max(length, 2), y + row * 0.8,
                                          fill=self._shade(number, highest), width=0)
            canvas.create_text(label_width + length + 6, middle, text=end, anchor="w", fill=primary, font=FONT)
            clickable = self._clickable(canvas, [bar, label], pick(name) if pick else None)
            tip = item[3] if len(item) > 3 else f"{name} : {end}"
            self._tooltip(canvas, bar, tip + ("\n" + _("Clic : voir ces offres dans Résultats") if clickable else ""))

    def _split(self, canvas: tk.Canvas, counts: Counter, empty: str, order: list[str] | None = None,
               pick=None) -> None:
        """Parts of a whole in one bar split in coloured pieces, with a legend under it: "Remote 61 %"."""
        colors = COLORS[self.theme]
        if not counts:
            self._empty(canvas, empty)
            return
        unstated = value("non précisé")
        names = ([name for name in order if counts[name]] if order else
                 sorted((name for name in counts if name != unstated), key=lambda name: -counts[name]))
        if not order and counts[unstated]:
            names.append(unstated)  # "not stated" last
        width = max(canvas.winfo_width(), 200)
        font = tkfont.nametofont(FONT)
        total = sum(counts[name] for name in names)
        x, legend_x = 4.0, 4
        for index, name in enumerate(names):
            part = (width - 8) * counts[name] / total
            fill = NOT_STATED_COLOR if name == unstated else PARTS[index % len(PARTS)]
            piece = canvas.create_rectangle(x, 2, x + part, 28, fill=fill, outline=self.background, width=1)
            text = f"{name} {share(counts[name], total)}"
            items = [piece]
            if font.measure(text) + 12 < part:
                items.append(canvas.create_text(x + part / 2, 15, text=text, fill=_ink_on(fill), font=FONT))
            clickable = self._clickable(canvas, items, pick(name) if pick else None)
            tip = f"{name} : {counts[name]} · {share(counts[name], total)}"
            for item in items:
                self._tooltip(canvas, item, tip + ("\n" + _("Clic : voir ces offres dans Résultats")
                                                   if clickable else ""))
            x += part
            # legend: a square of the colour and the name with its number
            entry = f"{name}  {counts[name]} · {share(counts[name], total)}"
            if legend_x + 14 + font.measure(entry) < width:
                canvas.create_rectangle(legend_x, 40, legend_x + 10, 50, fill=fill, width=0)
                canvas.create_text(legend_x + 14, 45, text=entry, anchor="w", fill=colors["ink"][1], font=FONT)
                legend_x += 14 + font.measure(entry) + 18

    def _heatmap(self, canvas: tk.Canvas, empty: str, today: date, days: int | None) -> None:
        """The categories (lines) week by week (columns): each cell its number of offers, the darker or greener
        the more; a total at the end of each line. A click on a category shows its offers."""
        colors = COLORS[self.theme]
        primary, secondary, muted, gridline = colors["ink"]
        heading, _row, _other, _hover, nothing = colors["table"]
        found = [day for offer in self.all_offers if (day := day_of(offer, "Trouvée le"))]
        weeks = [week for week, _count, _change in weekly(found, days, today)] if found else []
        if not weeks or not self.offers:
            self._empty(canvas, empty)
            return
        width = max(canvas.winfo_width(), 300)
        font = tkfont.nametofont(FONT)
        bold = tkfont.nametofont("RJBold")
        category_count = Counter(value(offer.get("Catégorie", "")) or value("non précisé") for offer in self.offers)
        names = [name for name, _count in category_count.most_common(7)]
        has_rest = len(category_count) > 7
        label_width = min(int(width * 0.3), max(font.measure(name) for name in names + [_("Autres")]) + 16)
        total_width = bold.measure("0000") + 16
        cell = max(40, (width - label_width - total_width) / len(weeks))
        shown_weeks = weeks[-max(1, int((width - label_width - total_width) // cell)):]
        cells = Counter()
        for offer in self.all_offers:
            day = day_of(offer, "Trouvée le")
            if not day:
                continue
            name = value(offer.get("Catégorie", "")) or value("non précisé")
            cells[(name if name in names else _("Autres"), monday(day))] += 1
        lines = names + ([_("Autres")] if has_rest else [])
        highest = max([cells[(name, week)] for name in lines for week in shown_weeks] + [1])
        # heading: the weeks, then the total
        canvas.create_rectangle(0, 0, width, self.row, fill=heading, width=0)
        for index, week in enumerate(shown_weeks):
            x = label_width + index * cell + cell / 2
            canvas.create_text(x, self.row / 2, text=f"{week.day:02d}/{week.month:02d}", fill=secondary, font=FONT)
        total_x = label_width + len(shown_weeks) * cell
        canvas.create_text(total_x + total_width / 2, self.row / 2, text=_("Total"), fill=secondary, font=bold)
        for line_index, name in enumerate(lines):
            y = self.row + line_index * self.row
            label = canvas.create_text(label_width - 8, y + self.row / 2, text=_fit(font, name, label_width - 14),
                                       anchor="e", fill=secondary, font=FONT)
            if name != _("Autres"):
                self._clickable(canvas, [label], ("Catégorie", name))
            for index, week in enumerate(shown_weeks):
                count = cells[(name, week)]
                x0 = label_width + index * cell
                # the colour of the gradient, faded towards the background for the small numbers: a table of
                # mostly small numbers stays light, the big ones stand out
                fill = _mix(nothing, self._shade(count, highest), 0.35 + 0.65 * count / highest) if count else nothing
                box = canvas.create_rectangle(x0 + 1, y + 1, x0 + cell - 1, y + self.row - 1, fill=fill, width=0)
                canvas.create_text(x0 + cell / 2, y + self.row / 2, text=str(count) if count else "·",
                                   fill=_ink_on(fill) if count else muted, font=FONT)
                self._tooltip(canvas, box, _("{category} · semaine du {date} : {count}").format(
                    category=name, date=f"{week.day:02d}/{week.month:02d}", count=count))
            total = sum(cells[(name, week)] for week in shown_weeks)
            canvas.create_text(total_x + total_width / 2, y + self.row / 2, text=str(total), fill=primary, font=bold)
        canvas.create_line(total_x, 0, total_x, self.row * (len(lines) + 1), fill=gridline)

    def _table(self, canvas: tk.Canvas, headings: list[str], widths: list[float], rows: list[list[str]],
               faint: set[int] | None = None, on_click=None, on_double=None, hint: str = "") -> None:
        """A table: headings, then one line per row (every other one a little darker), the line under the mouse
        lit; on_click(index) or on_double(index) for a click or a double-click on a line."""
        colors = COLORS[self.theme]
        primary, secondary, muted, _grid = colors["ink"]
        heading, row_fill, other_fill, hover_fill, _nothing = colors["table"]
        width = max(canvas.winfo_width(), 300)
        font, bold = tkfont.nametofont(FONT), tkfont.nametofont("RJBold")
        lefts = [width * sum(widths[:index]) for index in range(len(widths))]
        spans = [width * share_ for share_ in widths]
        canvas.create_rectangle(0, 0, width, self.row, fill=heading, width=0)
        for index, text in enumerate(headings):
            anchor = "w" if index == 0 else "e"
            x = lefts[index] + 8 if anchor == "w" else lefts[index] + spans[index] - 8
            canvas.create_text(x, self.row / 2, text=_fit(bold, text, spans[index] - 12), anchor=anchor, fill=secondary,
                               font=bold)
        for number, cells in enumerate(rows):
            y = self.row + number * self.row
            fill = row_fill if number % 2 == 0 else other_fill
            line = canvas.create_rectangle(0, y, width, y + self.row, fill=fill, width=0)
            ink = muted if faint and number in faint else primary
            items = [line]
            for index, text in enumerate(cells):
                anchor = "w" if index == 0 else "e"
                x = lefts[index] + 8 if anchor == "w" else lefts[index] + spans[index] - 8
                items.append(canvas.create_text(x, y + self.row / 2, text=_fit(font, text, spans[index] - 12),
                                                anchor=anchor, fill=ink, font=FONT))
            if on_click or on_double:
                for item in items:
                    if on_click:
                        canvas.tag_bind(item, "<Button-1>", lambda e, n=number: on_click(n))
                    if on_double:
                        canvas.tag_bind(item, "<Double-Button-1>", lambda e, n=number: on_double(n))
                    canvas.tag_bind(item, "<Enter>", lambda e, r=line: (canvas.itemconfigure(r, fill=hover_fill),
                                                                        canvas.configure(cursor="hand2")))
                    canvas.tag_bind(item, "<Leave>", lambda e, r=line, f=fill: (canvas.itemconfigure(r, fill=f),
                                                                                canvas.configure(cursor="")))
        if hint:
            canvas.create_text(4, self.row * (len(rows) + 1) + 8, text=hint, anchor="nw", fill=muted, font=FONT,
                               width=width - 8)

    def _sites_table(self, canvas: tk.Canvas) -> None:
        """How useful each site you search is, most useful first; those that bring nothing in faint."""
        sources = self.settings.get("sources", {})
        enabled = [key for key in app_settings.SITE_NAMES if sources.get(key, True)]
        rows = site_rows(self.offers, self.all_offers, self.history_sites, enabled)
        shown = [[_(app_settings.SITE_NAMES[row["key"]]).split(" (")[0],
                  str(row["kept"]), row["share"],
                  "–" if row["found"] is None else str(row["found"]),
                  row["latest"].strftime("%d/%m/%Y") if row["latest"] else "–",
                  "–" if row["seconds"] is None else duration(row["seconds"])] for row in rows]

        def show(index: int) -> None:
            key = rows[index]["key"]
            if key != "companies" and self.pick:
                self.pick("Site", SITE_SOURCES[key])
        self._table(canvas, [_("Site"), _("Dans le fichier"), _("Part"), _("Trouvées (dernière recherche)"),
                             _("Dernière offre"), _("Durée")], [0.3, 0.12, 0.08, 0.2, 0.16, 0.14], shown,
                    faint={index for index, row in enumerate(rows) if not row["kept"]}, on_click=show,
                    hint=_("Un site qui trouve des offres mais n'en garde aucune : tes filtres les écartent. Un site "
                           "qui n'en trouve aucune peut être décoché dans l'onglet Sites. Clic sur un site : voir "
                           "ses offres dans Résultats."))

    def _zone_table(self, canvas: tk.Canvas) -> None:
        """Applications, interviews, refusals and response rate in Cyprus, in Europe / the world and in the USA."""
        rows = zone_rows(self.applications)
        shown = [[value(row["name"]), str(row["applied"]), str(row["interviews"]), str(row["refused"]), row["rate"]]
                 for row in rows]

        def show(index: int) -> None:
            if self.pick:
                self.pick("Zone", value(rows[index]["name"]))
        self._table(canvas, [_("Zone"), _("Candidatures"), _("Entretiens"), _("Refus"), _("Taux de réponse")],
                    [0.32, 0.17, 0.17, 0.17, 0.17], shown,
                    faint={index for index, row in enumerate(rows) if not row["applied"]}, on_click=show,
                    hint=_("Sur la période choisie. Taux de réponse : entretiens et refus reçus pour les "
                           "candidatures envoyées. Clic sur une zone : voir ses offres dans Résultats."))

    def _main_cities(self, canvas: tk.Canvas) -> None:
        """The three main cities over the period: offers, share of all the offers, average and median salary."""
        rows = main_city_rows(self.offers)

        def euros(amount: int | None) -> str:
            return "–" if amount is None else f"{self._euros(amount)} €"
        shown = [[row["name"], str(row["count"]), row["share"], euros(row["mean"]), euros(row["median"]),
                  str(row["with_salary"])] for row in rows]

        def show(index: int) -> None:
            if self.pick:
                self.pick("", rows[index]["name"])
        self._table(canvas, [_("Ville"), _("Offres"), _("Part de toutes les offres"), _("Salaire moyen"),
                             _("Salaire médian"), _("Offres avec salaire")], [0.2, 0.12, 0.2, 0.16, 0.16, 0.16], shown,
                    faint={index for index, row in enumerate(rows) if not row["count"]}, on_click=show,
                    hint=_("Sur la période choisie. Salaires en € brut par mois, sur les offres qui en donnent un (les "
                           "dollars et les livres convertis au taux du jour). Clic sur une ville : voir "
                           "ses offres dans Résultats."))

    def _ranges(self, canvas: tk.Canvas, group, empty: str, pick=None) -> None:
        """Each group (category, city) on a line from its lowest to its highest salary, with a dot on its median;
        faint when it rests on fewer than FEW offers. A common scale, marked every 1 000 €."""
        colors = COLORS[self.theme]
        primary, secondary, muted, gridline = colors["ink"]
        pay: dict[str, list[int]] = {}
        for offer in self.offers:
            amount = salary(offer)
            if amount:
                pay.setdefault(group(offer), []).append(amount)
        if not pay:
            self._empty(canvas, empty)
            return
        groups = sorted(pay.items(), key=lambda item: -statistics.median(item[1]))[:8]
        width, height = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 120)
        font = tkfont.nametofont(FONT)
        line = font.metrics("linespace")
        label_width = min(int(width * 0.34), max(font.measure(name) for name, _amounts in groups) + 16)
        end_width = font.measure("0 000 € (00)") + 14
        low = min(min(amounts) for _name, amounts in groups) // 1000 * 1000
        high = (max(max(amounts) for _name, amounts in groups) // 1000 + 1) * 1000
        left, right, bottom = label_width + 6, width - end_width, height - line - 6
        row = min(line + 12, (bottom - 4) / len(groups))

        def x_of(amount: float) -> float:
            return left + (right - left) * (amount - low) / (high - low)
        step = 1000 if (high - low) / 1000 <= 8 else 2000
        for mark in range(low, high + 1, step):  # the scale
            canvas.create_line(x_of(mark), 0, x_of(mark), bottom, fill=gridline)
            canvas.create_text(x_of(mark), bottom + line / 2 + 3, text=self._euros(mark), fill=muted, font=FONT)
        best = max(statistics.median(amounts) for _name, amounts in groups)
        for index, (name, amounts) in enumerate(groups):
            lowest, median, highest, count = spread(amounts)
            y = 4 + index * row + row / 2
            few = count < FEW
            color = colors["faint"] if few else self._shade(median, best)
            label = canvas.create_text(label_width - 6, y, text=_fit(font, name, label_width - 12), anchor="e",
                                       fill=muted if few else secondary, font=FONT)
            stroke = canvas.create_line(x_of(lowest), y, x_of(highest), y, fill=color, width=4, capstyle="round")
            dot = canvas.create_oval(x_of(median) - 6, y - 6, x_of(median) + 6, y + 6, fill=color,
                                     outline=primary if not few else muted, width=1)
            canvas.create_text(right + 8, y, text=f"{self._euros(median)} € ({count})", anchor="w",
                               fill=muted if few else primary, font=FONT)
            tip = _("{name} : médiane {median} €/mois, de {low} à {high}, {count} offre(s)").format(
                name=name, median=self._euros(median), low=self._euros(lowest), high=self._euros(highest), count=count)
            if few:
                tip += "\n" + _("Peu d'offres : une indication, pas une règle.")
            clickable = self._clickable(canvas, [stroke, dot, label], pick(name) if pick else None)
            if clickable:
                tip += "\n" + _("Clic : voir ces offres dans Résultats")
            for item in (stroke, dot):
                self._tooltip(canvas, item, tip)

    def _bands(self, canvas: tk.Canvas, amounts: list[int], empty: str) -> None:
        """The offers by salary band (columns), with a dashed line at your minimum salary."""
        colors = COLORS[self.theme]
        primary, _secondary, muted, gridline = colors["ink"]
        bands = salary_bands(amounts)
        if not bands:
            self._empty(canvas, empty)
            return
        width, height = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 120)
        font = tkfont.nametofont(FONT)
        line = font.metrics("linespace")
        top, bottom, left = line + 8, height - line - 8, 8
        slot = (width - 2 * left) / len(bands)
        highest = max(count for _low, _high, count in bands)
        every = max(1, math.ceil((font.measure("0 000–0 000") + 8) / slot))
        canvas.create_line(left, bottom, width - left, bottom, fill=gridline)
        for index, (low, high, count) in enumerate(bands):
            x0, x1 = left + index * slot + slot * 0.1, left + (index + 1) * slot - slot * 0.1
            if index % every == 0:
                canvas.create_text((x0 + x1) / 2, bottom + line / 2 + 4,
                                   text=f"{self._euros(low)}–{self._euros(high)}", fill=muted, font=FONT)
            if not count:
                continue
            y0 = bottom - (bottom - top) * count / highest
            bar = canvas.create_rectangle(x0, y0, x1, bottom, fill=self._shade(count, highest), width=0)
            canvas.create_text((x0 + x1) / 2, y0 - line / 2 - 2, text=str(count), fill=primary, font=FONT)
            self._tooltip(canvas, bar, _("de {low} à {high} € : {count} offre(s)").format(
                low=self._euros(low), high=self._euros(high), count=count))
        minimum = self._minimum()
        if minimum and bands[0][0] <= minimum <= bands[-1][1]:  # your minimum, where it falls among the bands
            first = bands[0][0]
            step = bands[0][1] - first
            x = left + slot * (minimum - first) / step
            canvas.create_line(x, top - 4, x, bottom, fill=colors["change"][1], width=2, dash=(5, 3))
            above = sum(1 for amount in amounts if amount >= minimum)
            text = _("ton minimum : {amount} € · {share} au-dessus").format(amount=self._euros(minimum),
                                                                          share=share(above, len(amounts)))
            anchor = "w" if x + font.measure(text) + 8 < width else "e"
            canvas.create_text(x + (6 if anchor == "w" else -6), top - 4, text=text, anchor=anchor,
                               fill=colors["change"][1], font=FONT)

    def _best_paid(self, canvas: tk.Canvas, empty: str) -> None:
        """The 10 offers of the period that pay most: a double-click opens one."""
        paid = sorted(((amount, offer) for offer in self.offers if (amount := salary(offer))), key=lambda pair: -pair[0])
        if not paid:
            self._empty(canvas, empty)
            return
        top = paid[:10]
        rows = [[offer.get("Titre", ""), offer.get("Entreprise", "") if is_company_name(offer.get("Entreprise", ""))
                 else "–", f"{self._euros(amount)} €", offer.get("Site", "")] for amount, offer in top]

        def open_offer(index: int) -> None:
            link = top[index][1].get("Lien", "")
            if link:
                webbrowser.open(link)
        self._table(canvas, [_("Offre"), _("Entreprise"), _("Salaire (€ / mois)"), _("Site")], [0.5, 0.22, 0.14, 0.14],
                    rows, on_double=open_offer, hint=_("Double-clic sur une offre pour l'ouvrir."))

    def _tooltip(self, canvas: tk.Canvas, item: int, text: str) -> None:
        """Shows the exact value next to the pointer while it is over the item."""
        colors = COLORS[self.theme]

        def show(event=None) -> None:
            if event is None or not hasattr(event, "x"):
                return  # some Tk versions (Ubuntu 22.04) may call a canvas item's binding without its event
            # The tooltip must never be under the pointer: there it hid the bar, the pointer "left" the bar,
            # the tooltip went, the pointer was back on the bar... an endless loop that froze the window.
            # So it goes up-right of the pointer, or up-left when there is no room on the right, or below it
            # at the top of the chart; and it is disabled, so the pointer never "enters" it.
            canvas.delete("tooltip")
            label = canvas.create_text(0, 0, text=text, fill=colors["ink"][0], font=FONT, tags="tooltip",
                                       state="disabled")
            x0, y0, x1, y1 = canvas.bbox(label)
            right = event.x + 14 + (x1 - x0) + 6 <= canvas.winfo_width()
            above = event.y - 14 - (y1 - y0) - 3 >= 0
            anchor = ("s" if above else "n") + ("w" if right else "e")
            canvas.itemconfigure(label, anchor=anchor)
            canvas.coords(label, event.x + (14 if right else -14), event.y + (-14 if above else 14))
            x0, y0, x1, y1 = canvas.bbox(label)
            box = canvas.create_rectangle(x0 - 6, y0 - 3, x1 + 6, y1 + 3, fill=colors["tip"],
                                          outline=colors["ink"][3], tags="tooltip", state="disabled")
            canvas.tag_lower(box, label)

        canvas.tag_bind(item, "<Enter>", show, add="+")
        canvas.tag_bind(item, "<Motion>", show, add="+")
        canvas.tag_bind(item, "<Leave>", lambda *_event: canvas.delete("tooltip"), add="+")  # event or not


def _fit(font: tkfont.Font, text: str, room: float) -> str:
    """The text whole if it fits in room pixels, else cut with "…" (the tooltip gives it whole)."""
    if font.measure(text) <= room:
        return text
    while text and font.measure(text + "…") > room:
        text = text[:-1]
    return text.rstrip() + "…"


def _mix(start: str, end: str, ratio: float) -> str:
    """The colour ratio of the way from start to end ("#rrggbb")."""
    first, last = (tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) for color in (start, end))
    return "#" + "".join(f"{round(a + (b - a) * ratio):02x}" for a, b in zip(first, last))


def _ink_on(fill: str) -> str:
    """Dark or white text, whichever reads best on that colour."""
    red, green, blue = (int(fill[i:i + 2], 16) for i in (1, 3, 5))
    return "#1c1c1c" if 0.299 * red + 0.587 * green + 0.114 * blue > 150 else "#ffffff"


def salary(offer: dict) -> int | None:
    """The middle of the offer's salary range in € per month ("1 500–2 000 €/mois" -> 1750), None without one.
    A salary in dollars or pounds is converted at the rates of the last search (see rates.py)."""
    match = re.fullmatch(r"([\d ]+?)(?:–([\d ]+?))? *([€$£]) */mois", offer.get("Salaire", "").strip())
    if not match:
        return None
    low = int(match.group(1).replace(" ", ""))
    high = int((match.group(2) or match.group(1)).replace(" ", ""))
    return round(rates.to_euros((low + high) / 2, match.group(3)))


def city(offer: dict) -> str:
    """The Cypriot city of the offer, as named in CITIES; "Télétravail" or "Autres" when it has none."""
    location = offer.get("Ville", "").lower()
    places = [(location.find(alias), name) for name, aliases in CITIES.items() for alias in aliases
              if re.search(rf"\b{re.escape(alias)}", location)]
    if places:
        return min(places)[1]  # the first city the offer names
    if offer.get("Mode de travail") == "Télétravail" or "remote" in location:
        return _("Télétravail")
    return _("Chypre, ville non précisée") if "cyprus" in location else _("Autres")
