"""What the offer sheet of the Results tab says about an offer: its description laid out in paragraphs, and its
salary compared with the median of its category. No window needed: tested in tests/test_offer_sheet.py."""
import re
import statistics

from i18n import _, value
from window.stats_view import FEW, salary

# Words that start a part of a job description: a new paragraph before them
HEADINGS = (r"(?:Responsibilities|Requirements|Qualifications|What you(?:'ll| will)? (?:do|bring|need|get)|"
            r"What we (?:offer|expect|are looking for)|We offer|Benefits|About (?:the role|the job|us|you|the company)|"
            r"Your role|Your profile|Key responsibilities|Key requirements|Skills|Job description|Duties|"
            r"Who you are|Nice to have|Must have|The role|Main tasks|Perks|Responsabilités|Profil recherché|"
            r"Missions|Avantages|Compétences)")
HEADING_START = re.compile(rf"^{HEADINGS}\b")  # with their capital letter: "skills" inside a sentence is no title


def format_description(text: str) -> str:
    """The description in paragraphs: a blank line before each part (Requirements, Benefits...), each bullet on
    its own line. The sites give it as one long line."""
    text = re.sub(r"\s*[•●▪◦]\s*", "\n• ", text or "")
    text = re.sub(rf"\s*(?<![\w'])(?={HEADINGS}\b\s*[:\-–]?)", "\n\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def heading_lines(text: str) -> list[int]:
    """The lines (from 1, as the Text widget counts) that start a part of the description."""
    return [number for number, line in enumerate(text.split("\n"), start=1) if HEADING_START.match(line.strip())]


def salary_comparison(offer: dict, offers: list[dict]) -> str:
    """"2 400 € a month · 13 % above the median of the data offers (2 125 €, 38 offers)"; the salary as it is
    in dollars or pounds converted to euros ("≈ 2 200 € (2 400 $)"); "" without a salary."""
    amount = salary(offer)
    if amount is None:
        return offer.get("Salaire", "")
    category = offer.get("Catégorie", "")
    shown = value(category) or _("non précisé")
    pay = [found for other in offers if other.get("Catégorie", "") == category and (found := salary(other))]
    money = f"{amount:,} €".replace(",", " ")
    written = offer.get("Salaire", "").replace("/mois", "").strip()
    if "€" not in written:  # in dollars or pounds: converted at the day's rate, the amount written kept beside
        money = f"≈ {money} ({written})"
    if len(pay) < FEW:
        return _("{salary} par mois · trop peu d'offres « {category} » avec un salaire pour comparer").format(
            salary=money, category=shown)
    median = round(statistics.median(pay))
    gap = round(100 * (amount - median) / median)
    where = (_("au niveau de la médiane") if gap == 0 else
             _("{gap} % au-dessus de la médiane").format(gap=gap) if gap > 0 else
             _("{gap} % en dessous de la médiane").format(gap=-gap))
    return _("{salary} par mois · {where} des offres « {category} » ({median} €, {count} offres)").format(
        salary=money, where=where, category=shown, median=f"{median:,}".replace(",", " "), count=len(pay))
