"""The statistics as a report you can keep or show: an A4 page (HTML with its charts drawn in SVG), turned into a PDF
by Edge or Chrome without opening them. Without either, the page opens in the browser, to print it as a PDF.

It follows the period chosen in the Statistics tab and holds what the tab shows: the key figures, the offers per
week, Limassol / Nicosia / Larnaca, the categories, the sites, work modes and experience, the salaries, the
applications. Standard library only.
"""
import html
import os
import shutil
import statistics
import subprocess
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

from i18n import _, value
from window import stats_view as sv
from window.common import NO_WINDOW, STATUSES, duration

GRADIENT = sv.GRADIENT
CSS = """
@page { size: A4; margin: 13mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #1c1c1c; font-size: 10.5pt; margin: 0; }
header { background: #1f5fbf; color: #fff; padding: 12px 16px; border-radius: 6px; }
header h1 { margin: 0; font-size: 17pt; }
header p { margin: 3px 0 0; color: #d6e4fa; }
h2 { font-size: 12.5pt; margin: 20px 0 6px; padding-bottom: 3px; border-bottom: 2px solid #e1e0d9; }
.sentence { font-weight: 600; margin: 12px 0 6px; }
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 8px; }
.card { border: 1px solid #e1e0d9; border-left: 5px solid #2a78d6; border-radius: 4px; padding: 6px 10px; }
.card b { display: block; font-size: 17pt; }
.card span { color: #52514e; font-size: 9.5pt; }
.card i { display: block; font-style: normal; font-size: 9pt; }
.up { color: #1e7d45; } .down { color: #b3261e; } .muted { color: #898781; }
table { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
th { background: #efeee9; text-align: right; padding: 4px 6px; font-weight: 600; }
td { padding: 3px 6px; text-align: right; border-bottom: 1px solid #efeee9; }
th:first-child, td:first-child { text-align: left; }
tr.faint td { color: #a3a29c; }
.note { color: #6b6a66; font-size: 9pt; margin: 4px 0 0; }
section { break-inside: avoid; }
svg text { font-family: "Segoe UI", Arial, sans-serif; }
"""


def shade(number: float, highest: float) -> str:
    """The colour of the bars of the app (light look): along the gradient, from the share of the highest one."""
    ratio = max(0.0, min(1.0, number / highest)) if highest > 0 else 1.0
    for (start, first), (end, last) in zip(GRADIENT, GRADIENT[1:]):
        if ratio <= end:
            return sv._mix(first, last, (ratio - start) / (end - start))
    return GRADIENT[-1][1]


def _e(text) -> str:
    return html.escape(str(text))


def _euros(amount) -> str:
    return "–" if amount is None else f"{round(amount):,} €".replace(",", " ")


def _table(headings: list[str], rows: list[list], faint: set[int] = frozenset()) -> str:
    head = "".join(f"<th>{_e(text)}</th>" for text in headings)
    body = "".join(f"<tr{' class=faint' if index in faint else ''}>" + "".join(f"<td>{_e(cell)}</td>" for cell in row)
                   + "</tr>" for index, row in enumerate(rows))
    return f"<table><tr>{head}</tr>{body}</table>"


def _weeks_svg(weeks: list, searches: Counter, known) -> str:
    """The offers per week as columns, each with its number, its date, its change and the searches of the week."""
    width, height, bottom = 700, 230, 170
    slot = (width - 20) / max(1, len(weeks))
    highest = max([count for _week, count, _change in weeks] + [1])
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img">',
             f'<line x1="10" y1="{bottom}" x2="{width - 10}" y2="{bottom}" stroke="#e1e0d9"/>']
    for index, (week, count, change) in enumerate(weeks):
        x0 = 10 + index * slot + slot * 0.18
        bar = slot * 0.64
        middle = x0 + bar / 2
        top = bottom - (bottom - 25) * count / highest
        if count:
            parts.append(f'<rect x="{x0:.1f}" y="{top:.1f}" width="{bar:.1f}" height="{bottom - top:.1f}" '
                         f'fill="{shade(count, highest)}"/>')
            parts.append(f'<text x="{middle:.1f}" y="{top - 5:.1f}" font-size="11" text-anchor="middle">{count}</text>')
        parts.append(f'<text x="{middle:.1f}" y="{bottom + 15}" font-size="10" text-anchor="middle" '
                     f'fill="#6b6a66">{week.day:02d}/{week.month:02d}</text>')
        mark = sv.change_mark(change)
        color = "#1e7d45" if mark.startswith("▲") else "#b3261e" if mark.startswith("▼") else "#6b6a66"
        parts.append(f'<text x="{middle:.1f}" y="{bottom + 30}" font-size="10" text-anchor="middle" '
                     f'fill="{color}">{_e(mark)}</text>')
        if known is not None and week >= known:
            parts.append(f'<text x="{middle:.1f}" y="{bottom + 45}" font-size="9.5" text-anchor="middle" '
                         f'fill="#6b6a66">{_e(_("{count} recherche(s)").format(count=searches[week]))}</text>')
    return "".join(parts) + "</svg>"


def _bars_svg(items: list[tuple[str, int, str]]) -> str:
    """Horizontal bars: (name, number, text at the end)."""
    if not items:
        nothing = _e(_("Rien sur cette période."))
        return f'<p class="note">{nothing}</p>'
    width, row = 700, 20
    label, end = 230, 110
    highest = max(number for _name, number, _end in items) or 1
    parts = [f'<svg viewBox="0 0 {width} {row * len(items) + 4}" width="100%" role="img">']
    for index, (name, number, text) in enumerate(items):
        y = 2 + index * row
        length = (width - label - end) * number / highest
        parts.append(f'<text x="{label - 8}" y="{y + 14}" font-size="10.5" text-anchor="end" fill="#52514e">'
                     f'{_e(name)}</text>')
        parts.append(f'<rect x="{label}" y="{y + 4}" width="{max(length, 2):.1f}" height="12" '
                     f'fill="{shade(number, highest)}"/>')
        parts.append(f'<text x="{label + length + 6:.1f}" y="{y + 14}" font-size="10.5">{_e(text)}</text>')
    return "".join(parts) + "</svg>"


def build(offers: list[dict], history: dict, settings: dict, period: str, today: date) -> str:
    """The report as an HTML page."""
    days = next(days for key, _name, days in sv.PERIODS if key == period)
    period_name = _(next(name for key, name, _days in sv.PERIODS if key == period))
    mine = sv.in_period(offers, days, "Trouvée le", today)
    applications = ([offer for offer in sv.in_period(offers, days, "Statut modifié le", today) if offer.get("Statut")]
                    if days else [offer for offer in offers if offer.get("Statut")])
    statuses = Counter(offer.get("Statut", "") for offer in applications)
    applied = sum(statuses[status] for status in sv.APPLIED)
    answers = statuses["Entretien"] + statuses["Refusé"]
    pay = [amount for offer in mine if (amount := sv.salary(offer))]
    recent, before = sv.last_days_change(offers, today)
    trend = "up" if recent > before else "down" if recent < before else "muted"
    unstated = value("non précisé")
    out = [f"<!doctype html><html><head><meta charset='utf-8'><title>{_e(_('Rapport des statistiques'))}</title>"
           f"<style>{CSS}</style></head><body>",
           f"<header><h1>Retrieve Job · {_e(_('Rapport des statistiques'))}</h1>"
           f"<p>{_e(_('Période : {period}').format(period=period_name))} · "
           f"{_e(_('Fait le {date}').format(date=today.strftime('%d/%m/%Y')))}</p></header>"]

    # key figures
    cards = [(len(mine), _("offres trouvées sur la période"), ""),
             (recent, _("trouvées ces 7 derniers jours"), f"<i class='{trend}'>{_e(sv.change_text(recent, before))}</i>"),
             (applied, _("candidatures envoyées"), ""), (statuses["Entretien"], _("entretiens"), ""),
             (f"{round(100 * answers / applied)} %" if applied else "–", _("taux de réponse"), ""),
             (_euros(statistics.median(pay)) if pay else "–", _("salaire médian (€ brut / mois)"), "")]
    out.append("<div class='cards'>" + "".join(f"<div class='card'><b>{_e(number)}</b><span>{_e(caption)}</span>"
                                               f"{extra}</div>" for number, caption, extra in cards) + "</div>")

    # offers per week, with the searches
    found = [day for offer in offers if (day := sv.day_of(offer, "Trouvée le"))]
    runs = sv.runs_of(history)
    searches = Counter(sv.monday(day) for day, _new in runs)
    known = min(searches) if searches else None
    out.append(f"<section><h2>{_e(_('Offres trouvées par semaine'))}</h2>"
               + (_weeks_svg(sv.weekly(found, days, today), searches, known) if found else "") + "</section>")

    # the three cities
    cities = sv.main_city_rows(mine)
    out.append(f"<section><h2>{_e(_('Limassol, Nicosie et Larnaca'))}</h2>" + _table(
        [_("Ville"), _("Offres"), _("Part de toutes les offres"), _("Salaire moyen"), _("Salaire médian"),
         _("Offres avec salaire")],
        [[row["name"], row["count"], row["share"], _euros(row["mean"]), _euros(row["median"]), row["with_salary"]]
         for row in cities]) + "</section>")

    # categories, work modes, experience
    categories = Counter(value(offer.get("Catégorie", "")) or unstated for offer in mine)
    out.append(f"<section><h2>{_e(_('Offres par catégorie'))}</h2>" + _bars_svg(
        [(name, count, f"{count} · {sv.share(count, len(mine))}") for name, count in categories.most_common(10)])
        + "</section>")
    modes = Counter(value(offer.get("Mode de travail", "")) or unstated for offer in mine)
    experience = Counter(_(sv.experience_band(offer.get("Expérience", ""))) for offer in mine)
    out.append(f"<section><h2>{_e(_('Mode de travail'))} · {_e(_('Expérience demandée'))}</h2>" + _table(
        [_("Mode de travail"), _("Offres"), _("Part")],
        [[name, count, sv.share(count, len(mine))] for name, count in modes.most_common()])
        + "<br>" + _table([_("Expérience demandée"), _("Offres"), _("Part")],
                          [[_(band), experience[_(band)], sv.share(experience[_(band)], len(mine))]
                           for band in sv.EXPERIENCE_BANDS]) + "</section>")

    # the sites
    import settings as app_settings
    sources = settings.get("sources", {})
    enabled = [key for key in app_settings.SITE_NAMES if sources.get(key, True)]
    sites = sv.site_rows(mine, offers, history.get("sites", {}), enabled)
    sites_title = _e(_("Ce que chaque site t'apporte"))
    out.append(f"<section><h2>{sites_title}</h2>" + _table(
        [_("Site"), _("Dans le fichier"), _("Part"), _("Trouvées (dernière recherche)"), _("Dernière offre"),
         _("Durée")],
        [[_(app_settings.SITE_NAMES[row["key"]]).split(" (")[0], row["kept"], row["share"],
          "–" if row["found"] is None else row["found"],
          row["latest"].strftime("%d/%m/%Y") if row["latest"] else "–",
          "–" if row["seconds"] is None else duration(row["seconds"])] for row in sites],
        faint={index for index, row in enumerate(sites) if not row["kept"]}) + "</section>")

    # salaries
    def ranges(group) -> list[list]:
        by: dict[str, list[int]] = {}
        for offer in mine:
            if (amount := sv.salary(offer)):
                by.setdefault(group(offer), []).append(amount)
        rows = []
        for name, amounts in sorted(by.items(), key=lambda item: -statistics.median(item[1]))[:10]:
            low, median, high, count = sv.spread(amounts)
            rows.append([name, _euros(low), _euros(median), _euros(high), count])
        return rows
    headings = [_("Plus bas"), _("Médiane"), _("Plus haut"), _("Offres")]
    few_note = _e(_("Peu d'offres : une indication, pas une règle."))
    category_rows, city_rows = ranges(lambda offer: value(offer.get("Catégorie", "")) or "?"), ranges(sv.city)
    out.append(f"<section><h2>{_e(_('Salaires par catégorie (€ brut / mois)'))}</h2>"
               + _table([_("Catégorie")] + headings, category_rows,
                        faint={index for index, row in enumerate(category_rows) if row[-1] < sv.FEW})
               + f"<h2>{_e(_('Salaires par ville (€ brut / mois)'))}</h2>"
               + _table([_("Ville")] + headings, city_rows,
                        faint={index for index, row in enumerate(city_rows) if row[-1] < sv.FEW})
               + f"<p class='note'>{few_note} (&lt; {sv.FEW})</p></section>")
    bands = sv.salary_bands(pay)
    minimum = int(settings.get("min_salary") or 0)
    above = sv.share(sum(1 for amount in pay if amount >= minimum), len(pay))
    minimum_note = _e(_("ton minimum : {amount} € · {share} au-dessus").format(
        amount=f"{minimum:,}".replace(",", " "), share=above))
    out.append(f"<section><h2>{_e(_('Offres par tranche de salaire'))}</h2>" + _bars_svg(
        [(f"{_euros(low)} – {_euros(high)}", count, str(count)) for low, high, count in bands])
        + (f"<p class='note'>{minimum_note}</p>" if minimum and pay else "") + "</section>")
    best = sorted(((amount, offer) for offer in mine if (amount := sv.salary(offer))), key=lambda pair: -pair[0])[:10]
    out.append(f"<section><h2>{_e(_('Les 10 offres les mieux payées'))}</h2>" + _table(
        [_("Offre"), _("Entreprise"), _("Salaire (€ / mois)"), _("Site")],
        [[offer.get("Titre", ""), offer.get("Entreprise", "") if sv.is_company_name(offer.get("Entreprise", ""))
          else "–", _euros(amount), offer.get("Site", "")] for amount, offer in best]) + "</section>")

    # applications
    out.append(f"<section><h2>{_e(_('Tes candidatures (statuts)'))}</h2>" + _table(
        [_("Statut"), _("Offres"), _("Part")],
        [[value(status), statuses[status], sv.share(statuses[status], len(applications))] for status in STATUSES])
        + "</section>")
    return "".join(out) + "</body></html>"


def browser() -> str | None:
    """Edge or Chrome, to turn the page into a PDF without showing them."""
    names = ["msedge", "chrome", "google-chrome", "chromium", "chromium-browser", "microsoft-edge"]
    places = []
    for folder in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if folder:
            places += [Path(folder) / "Microsoft/Edge/Application/msedge.exe",
                       Path(folder) / "Google/Chrome/Application/chrome.exe"]
    places += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
               Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    found = next((str(place) for place in places if place.exists()), None)
    return found or next((path for name in names if (path := shutil.which(name))), None)


def to_pdf(page: Path, pdf: Path, program: str | None = None) -> bool:
    """Prints the page to a PDF with Edge or Chrome, in the background; False when neither could."""
    program = program or browser()
    if not program:
        return False
    profile = tempfile.mkdtemp(prefix="retrieve-job-pdf-")  # its own profile: an Edge already open is not disturbed
    try:
        pdf.unlink(missing_ok=True)
        subprocess.run([program, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                        "--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={pdf}",
                        page.resolve().as_uri()], timeout=90, capture_output=True, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return pdf.exists() and pdf.stat().st_size > 0
