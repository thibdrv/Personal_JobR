"""Job sites for Andorra: TreballAndorra (offers on site, in Catalan or Spanish), AndorraTools, Turijobs and
Workable's offers there.

TreballAndorra publishes its offers as an RSS feed (WordPress' job feed, made for other programs to read; its
robots.txt allows everything). The feed is read once per run, newest first, until offers get too old, and every
search is matched against the titles here. Its offers are written in Catalan or Spanish, sometimes in French:
LOCAL_WORDS gives the words that mean the same as the English ones of your searches and job types ("comercial"
for sales, "atenció al client" for customer support), so they reach the right job type.

AndorraTools gathers the offers of the Andorran job boards on one page (its robots.txt allows programs, for search
results). Most of them link to BuscoFeina or Enxampa, whose terms forbid programs: the app keeps what AndorraTools
says (title, company, parish, contract) and never opens those links itself (common.NO_ROBOT_SITES). Turijobs
(hotels and restaurants) has a page of its offers in Andorra: only its first page is read, as its robots.txt keeps
programs off the pages after it.

The other Andorran job boards don't allow programs to read them (see the Information tab).
"""
import html
import re
from datetime import date, timedelta
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

from experience import contract_type, work_mode
from .common import Job, Settings, clean, fetch, has_word
from .international import workable

TREBALLANDORRA_FEED = "https://www.treballandorra.com/"
ANDORRATOOLS_JOBS = "https://andorratools.com/en/jobs-andorra/"
TURIJOBS_ANDORRA = "https://www.turijobs.com/es-es/ofertas-trabajo/andorra"
_ITEM = re.compile(r"<item>(.*?)</item>", re.DOTALL)

# English word of a search or job type -> the same in Catalan, Spanish and French (as job titles say it)
LOCAL_WORDS = {
    "sales": ["comercial", "vendes", "ventas", "venedor", "venedora", "vendedor", "vendedora", "vendeur", "vendeuse",
              "dependent", "dependenta", "dependiente", "dependienta"],
    "customer": ["atenció al client", "atención al cliente", "servei al client", "servicio al cliente",
                 "service client", "relació amb el client"],
    "customer support": ["atenció al client", "atención al cliente", "suport al client", "soporte al cliente",
                         "service client"],
    "customer service": ["atenció al client", "atención al cliente", "servei al client", "servicio al cliente",
                         "service client"],
    "support": ["suport", "soporte"],
    "data": ["dades", "datos", "données"],
    "data analyst": ["analista de dades", "analista de datos", "analyste de données"],
    "analyst": ["analista", "analyste"],
    "business analyst": ["analista de negoci", "analista de negocio"],
    "developer": ["desenvolupador", "desenvolupadora", "programador", "programadora", "développeur",
                  "développeuse"],
    "web developer": ["desenvolupador web", "programador web", "développeur web"],
    "web designer": ["dissenyador web", "dissenyadora web", "diseñador web", "diseñadora web"],
    "software engineer": ["enginyer de programari", "ingeniero de software"],
    "it": ["informàtic", "informàtica", "informático", "informática", "informatique", "sistemes", "sistemas"],
    "it support": ["suport informàtic", "soporte informático", "tècnic informàtic", "técnico informático",
                   "helpdesk"],
    "it technician": ["tècnic informàtic", "tècnica informàtica", "técnico informático", "tècnic de sistemes",
                      "técnico de sistemas"],
    "technician": ["tècnic", "tècnica", "técnico", "técnica", "technicien"],
    "account manager": ["gestor de comptes", "gestora de comptes", "gestor de cuentas", "gestor comercial"],
    "french": ["francès", "francés", "francesa", "français", "francophone"],
    "retention": ["retenció", "retención", "fidelització", "fidelización"],
}


def has_word_anywhere(text: str, word: str) -> bool:
    """has_word, or one of its Catalan, Spanish or French words ("comercial" for "sales")."""
    return any(has_word(text, each) for each in [word, *LOCAL_WORDS.get(word.lower().strip(), [])])


def local_title_matches(title: str, search: str) -> bool:
    """title_matches that also knows the local words: the whole search ("customer support": "atenció al client"),
    or each of its words ("junior developer": "Programador junior")."""
    search = search.strip()
    if has_word_anywhere(title, search):
        return True
    return bool(search) and all(has_word_anywhere(title, word) for word in search.split())


_offers: list[Job] | None = None  # the feed, read once per run


def treballandorra(session, keyword: str, settings: Settings) -> list[Job]:
    global _offers
    if _offers is None:
        _offers = _load_treballandorra(session, settings)
    return [job for job in _offers if local_title_matches(job.title, keyword)]


def _load_treballandorra(session, settings: Settings) -> list[Job]:
    """The newest offers, 10 a page, until they are older than the age kept (at most 3 times the pages set)."""
    oldest = date.today() - timedelta(days=settings.max_age_days) if settings.max_age_days else None
    jobs: list[Job] = []
    for page in range(1, 3 * settings.max_pages + 1):
        feed = fetch(session, TREBALLANDORRA_FEED, {"feed": "job_feed", "paged": page})
        found = [_treballandorra_job(item) for item in _ITEM.findall(feed)]
        known = {job.url for job in jobs}
        found = [job for job in found if job.url and job.title and job.url not in known]
        jobs += found
        if not found or (oldest and all(job.posted and job.posted < oldest.isoformat() for job in found)):
            break
    return jobs


def _treballandorra_job(item: str) -> Job:
    def field(tag: str) -> str:
        match = re.search(rf"<{tag}>(.*?)</{tag}>", item, re.DOTALL)
        text = match.group(1).strip() if match else ""
        return re.sub(r"^<!\[CDATA\[|\]\]>$", "", text).strip()

    try:
        posted = parsedate_to_datetime(field("pubDate")).date().isoformat()
    except (TypeError, ValueError):
        posted = ""
    place = clean(html.unescape(field("job_listing:location")))
    if re.fullmatch(r"(?i)n/?d|n/?a|-+", place):  # "n/d": not given
        place = ""
    kind = clean(html.unescape(field("job_listing:job_type")))  # "Contracte Fixe, Jornada Completa"
    text = clean(BeautifulSoup(html.unescape(field("content:encoded") or field("description")),
                               "html.parser").get_text(" "))
    return Job(
        source="TreballAndorra",
        title=clean(html.unescape(field("title"))),
        company=clean(html.unescape(field("job_listing:company") or field("dc:creator"))),
        # the parish when it says one, always with the country: the zone and the city filter know it then
        location=place if re.search(r"(?i)andorr", place) else ", ".join(part for part in (place, "Andorra") if part),
        url=clean(field("link")),
        posted=posted,
        description=text,
        contract=contract_type(kind, ""),
        work_mode=work_mode(kind, text),
    )


_andorratools_offers: list[Job] | None = None  # its list, read once per run


def andorratools(session, keyword: str, settings: Settings) -> list[Job]:
    global _andorratools_offers
    if _andorratools_offers is None:
        _andorratools_offers = _load_andorratools(session, settings)
    return [job for job in _andorratools_offers if local_title_matches(job.title, keyword)]


def _load_andorratools(session, settings: Settings) -> list[Job]:
    """The newest offers, 24 a page, until they are older than the age kept (at most 3 times the pages set)."""
    oldest = (date.today() - timedelta(days=settings.max_age_days)).isoformat() if settings.max_age_days else ""
    jobs: list[Job] = []
    for page in range(1, 3 * settings.max_pages + 1):
        soup = BeautifulSoup(fetch(session, ANDORRATOOLS_JOBS, {"page": page} if page > 1 else None), "html.parser")
        rows = soup.select("a[class*=_jobRow]")
        known = {job.url for job in jobs}
        found = [job for job in map(andorratools_job, rows) if job and job.url not in known]
        jobs += [job for job in found if not oldest or not job.posted or job.posted >= oldest]
        if not rows or (oldest and found and all(job.posted and job.posted < oldest for job in found)):
            break
    return jobs


def days_ago(text: str) -> int | None:
    """"Today" 0, "Yesterday" 1, "3 days ago" 3, "2 weeks ago" 14; None when it says no age."""
    text = text.lower()
    if "today" in text:
        return 0
    if "yesterday" in text:
        return 1
    match = re.search(r"(\d+)\s*(day|week|month|year)", text)
    if not match:
        return None
    return int(match.group(1)) * {"day": 1, "week": 7, "month": 30, "year": 365}[match.group(2)]


def andorratools_job(row) -> Job | None:
    """One row of AndorraTools' list; None for TreballAndorra's offers (read from its own feed, with their text)."""
    url = row.get("href", "")
    if not url.startswith("http") or "treballandorra.com" in url:
        return None

    def tag(kind: str) -> str:
        node = row.select_one(f"[class*=_{kind}]")
        return clean(node.get_text(" ")) if node else ""

    title = clean(row.select_one("h3").get_text(" ")) if row.select_one("h3") else ""
    if not title:
        return None
    # "AFGS · Enxampa Feina": the company, then the job board; "BuscoFeina" alone: no company said
    names = [clean(part) for part in tag("rowSubtitle").split("·")]
    age = days_ago(tag("rowDate"))
    parish = tag("tagLocation")
    kind = f"{tag('tagContract')} {tag('tagSchedule')}"  # "Permanent Full time"
    return Job(
        source="AndorraTools",
        title=title,
        company=names[0] if len(names) > 1 else "",
        location=parish if re.search(r"(?i)andorr", parish) else ", ".join(p for p in (parish, "Andorra") if p),
        url=url,
        posted=(date.today() - timedelta(days=age)).isoformat() if age is not None else "",
        contract=contract_type(kind, ""),
        work_mode=work_mode(kind, ""),
    )


_turijobs_offers: list[Job] | None = None  # its page of offers in Andorra, read once per run
# Turijobs' tags in Spanish -> words contract_type knows
_TURIJOBS_CONTRACTS = {"indefinido": "permanent", "temporal": "temporary", "jornada parcial": "part time",
                       "media jornada": "part time", "jornada completa": "full time", "prácticas": "internship",
                       "freelance": "freelance"}


def turijobs(session, keyword: str, settings: Settings) -> list[Job]:
    global _turijobs_offers
    if _turijobs_offers is None:
        soup = BeautifulSoup(fetch(session, TURIJOBS_ANDORRA), "html.parser")
        _turijobs_offers = [job for job in map(turijobs_job, soup.select("a[href*='/oferta-trabajo/']")) if job]
        _turijobs_offers = list({job.url: job for job in _turijobs_offers}.values())
    return [job for job in _turijobs_offers if local_title_matches(job.title, keyword)]


def turijobs_job(link) -> Job | None:
    """One card of Turijobs: its title, then the company, the place and tags ("Indefinido", "Exp: De 2 a 3 años")."""
    if not link.select_one("h2"):
        return None
    card = link.find_parent(lambda node: node.name == "div" and "rounded-lg" in (node.get("class") or []))
    if card is None:
        return None
    title = clean(link.get_text(" "))
    texts = [clean(span.get_text(" ")) for span in card.select("span")]
    texts = [text for text in texts if text and text != "Destacada"]
    after = texts[texts.index(title) + 1:] if title in texts else texts
    company = after[0] if after else ""
    place = after[1] if len(after) > 1 else ""
    tags = after[2:]
    kind = " ".join(_TURIJOBS_CONTRACTS.get(tag.lower(), "") for tag in tags)
    years = ""
    for tag in tags:
        match = re.match(r"(?i)exp:\D*(\d+)", tag)
        if match:
            years = f"{match.group(1)}+ ans"
        elif re.fullmatch(r"(?i)sin experiencia", tag):
            years = "0+ ans"
    return Job(
        source="Turijobs",
        title=title,
        company="" if re.fullmatch(r"(?i)empresa confidencial", company) else company,
        location=place if re.search(r"(?i)andorr", place) else ", ".join(p for p in (place, "Andorra") if p),
        url=link.get("href", "").split("?")[0],
        contract=contract_type(kind, ""),
        experience=years,  # what its card says, kept when the page doesn't say it in English
    )


def workable_andorra(session, keyword: str, settings: Settings) -> list[Job]:
    """The companies that recruit in Andorra with Workable."""
    return workable(session, keyword, settings, country="Andorra", source="Workable Andorra")
