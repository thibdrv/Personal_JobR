"""Remote-job boards with a free public API or feed: Remotive, RemoteOK, Jobicy, We Work Remotely, Himalayas,
Working Nomads, CryptoJobsList (crypto and fintech) and Jobgether.

Most boards give their whole list in one request, so it is downloaded once per run
and every search is matched against the job titles locally. Himalayas has a search of its own.
"""
import html
import json
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

from experience import contract_type, salary_range
from .common import REMOTE_COUNTRIES, Job, Settings, clean, fetch, in_countries, mentions_usa, title_matches

_feeds: dict[str, list[Job]] = {}


def remotive(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("remotive", _load_remotive, session, keyword, settings)


def remoteok(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("remoteok", _load_remoteok, session, keyword, settings)


def jobicy(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("jobicy", _load_jobicy, session, keyword, settings)


def weworkremotely(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("weworkremotely", _load_weworkremotely, session, keyword, settings)


def workingnomads(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("workingnomads", _load_workingnomads, session, keyword, settings)


def cryptojobslist(session, keyword: str, settings: Settings) -> list[Job]:
    return _matching("cryptojobslist", lambda s: _load_cryptojobslist(s, settings.max_pages), session, keyword,
                     settings)


def himalayas(session, keyword: str, settings: Settings) -> list[Job]:
    """Himalayas' search, limited to the offers open to people living in Cyprus (and in the USA, France or the UK,
    when you keep the remote offers for them)."""
    jobs: list[Job] = []
    countries = (["Cyprus"] + (["United States"] if settings.us_remote else [])
                 + [REMOTE_COUNTRIES[code].himalayas for code in settings.remote_countries if code in REMOTE_COUNTRIES])
    for country in countries:
        jobs += _himalayas(session, keyword, country, settings.max_pages)
    unique = {job.url: job for job in jobs if job.url and title_matches(job.title, keyword)}
    return list(unique.values())


def _himalayas(session, keyword: str, country: str, pages: int) -> list[Job]:
    jobs: list[Job] = []
    for page in range(pages):
        data = fetch(session, "https://himalayas.app/jobs/api/search",
                     {"q": keyword, "country": country, "page": page + 1}, as_json=True)
        for item in data.get("jobs", []):
            places = item.get("locationRestrictions") or []
            low, high = item.get("minSalary"), item.get("maxSalary")
            period = (item.get("salaryPeriod") or "").lower()
            jobs.append(Job(
                source="Himalayas",
                title=clean(html.unescape(item.get("title") or "")),
                company=clean(html.unescape(item.get("companyName") or "")),
                location=_himalayas_place(places),
                url=item.get("applicationLink") or item.get("guid") or "",
                posted=_date_from_seconds(item.get("pubDate")),
                description=_text(item.get("description")),
                contract=contract_type(item.get("employmentType") or "", ""),
                work_mode="Télétravail",
                salary=(_yearly(low, high, {"EUR": "€", "GBP": "£"}.get(item.get("currency") or "", "$"))
                        if period in ("annual", "yearly", "") else None),
            ))
        if len(data.get("jobs", [])) < 20:
            break
    return jobs


def _himalayas_place(places: list[str]) -> str:
    """"Cyprus" when it is open to Cyprus; else its countries, the ones you keep first ("France, Belgium")."""
    if not places:
        return "Worldwide"
    if "Cyprus" in places:
        return "Cyprus"
    kept = [place for place in places if in_countries(place, list(REMOTE_COUNTRIES)) or mentions_usa(place)]
    return ", ".join((kept + [place for place in places if place not in kept])[:5])


# Jobgether's search: a public API made to be read by programs (no key), allowed by its robots.txt at this address
JOBGETHER_URL = "https://jobgether.com/astroapi/ai/jobs.json"
_JOBGETHER_MODES = {"full remote": "Télétravail", "remote-first": "Télétravail", "remote first": "Télétravail",
                    "hybrid": "Hybride"}


def jobgether(session, keyword: str, settings: Settings) -> list[Job]:
    """Jobgether's remote offers open to people living in Cyprus (and in the USA, France or the UK when you keep
    them): its search does that sorting itself. No description: the offer's page is read like the other sites'."""
    places = (["cyprus"] + (["united-states"] if settings.us_remote else [])
              + [REMOTE_COUNTRIES[code].jobgether for code in settings.remote_countries if code in REMOTE_COUNTRIES])
    jobs: list[Job] = []
    for page in range(1, min(settings.max_pages, 10) + 1):  # it gives 10 pages at most
        data = fetch(session, JOBGETHER_URL, {"keyword": keyword, "locations": ",".join(places), "limit": 25,
                                              "sort": "date", "page": page}, as_json=True)
        for item in data.get("jobs", []):
            title = clean(item.get("title"))
            if not item.get("url") or not title_matches(title, keyword):
                continue
            jobs.append(Job(
                source="Jobgether",
                title=title,
                company=clean(item.get("company")),
                location=clean(item.get("location")) or "Remote",
                url=item["url"],
                posted=(item.get("postedAt") or "")[:10],
                contract=contract_type(item.get("contractType") or "", ""),
                work_mode=_JOBGETHER_MODES.get((item.get("remote") or "").lower(), "Télétravail"),
                salary=_jobgether_salary(item.get("salaryRange") or ""),
            ))
        if not (data.get("pagination") or {}).get("hasMore"):
            break
    return jobs


def _jobgether_salary(text: str) -> tuple[int, int, str] | None:
    """"125000-200000 USD" (a year) -> a monthly range; None in other currencies or without one."""
    match = re.fullmatch(r"\s*([\d.]+)\s*-\s*([\d.]+)\s*(EUR|USD|GBP)\s*", text)
    if not match:
        return None
    return _yearly(float(match.group(1)), float(match.group(2)), {"EUR": "€", "GBP": "£"}.get(match.group(3), "$"))


def _matching(name, loader, session, keyword: str, settings: Settings) -> list[Job]:
    if name not in _feeds:
        _feeds[name] = loader(session)
    allowed = [place.lower() for place in settings.remote_locations]
    return [job for job in _feeds[name]
            if title_matches(job.title, keyword)
            and _location_ok(job.location, allowed, settings.us_remote, settings.remote_countries)]


def _location_ok(location: str, allowed: list[str], us_remote: bool = False, countries: list[str] = ()) -> bool:
    # Many remote jobs are only open to people living in one country (often the USA, the UK).
    if in_countries(location, list(countries)):
        return True
    if mentions_usa(location):
        if us_remote:
            return True
        # "Remote - US" is for the USA, whatever its word "remote"; "Europe, LATAM, the U.S." is not only
        allowed = [place for place in allowed if place.lower() not in ("remote", "anywhere")]
        return any(place.lower() in location.lower() for place in allowed)
    location = location.lower()
    return not location or not allowed or any(place in location for place in allowed)


def _load_remotive(session) -> list[Job]:
    data = fetch(session, "https://remotive.com/api/remote-jobs", as_json=True)
    return [Job(
        source="Remotive",
        title=clean(item.get("title")),
        company=clean(item.get("company_name")),
        location=clean(item.get("candidate_required_location")),
        url=item.get("url", ""),
        posted=(item.get("publication_date") or "")[:10],
        description=_text(item.get("description")),
        contract=contract_type((item.get("job_type") or "").replace("_", "-"), ""),
        work_mode="Télétravail",
        salary=salary_range(f"salary {item.get('salary') or ''}"),
    ) for item in data.get("jobs", []) if item.get("url")]


def _load_remoteok(session) -> list[Job]:
    data = fetch(session, "https://remoteok.com/api", as_json=True)
    return [Job(
        source="RemoteOK",
        title=clean(html.unescape(item.get("position") or "")),
        company=clean(html.unescape(item.get("company") or "")),
        location=clean(item.get("location")),
        url=item.get("url", ""),
        posted=(item.get("date") or "")[:10],
        description=_text(item.get("description")),
        work_mode="Télétravail",
        salary=_yearly(item.get("salary_min"), item.get("salary_max"), "$"),
    ) for item in data if isinstance(item, dict) and item.get("position") and item.get("url")]


def _load_jobicy(session) -> list[Job]:
    data = fetch(session, "https://jobicy.com/api/v2/remote-jobs", {"count": 100}, as_json=True)
    return [Job(
        source="Jobicy",
        title=clean(html.unescape(item.get("jobTitle") or "")),
        company=clean(html.unescape(item.get("companyName") or "")),
        location=clean(item.get("jobGeo")),
        url=item.get("url", ""),
        posted=(item.get("pubDate") or "")[:10],
        description=_text(item.get("jobDescription")),
        contract=contract_type(" ".join(item.get("jobType") or []), ""),
        work_mode="Télétravail",
        salary=_yearly(item.get("annualSalaryMin"), item.get("annualSalaryMax"),
                       {"EUR": "€", "GBP": "£"}.get(item.get("salaryCurrency") or "", "$")),
    ) for item in data.get("jobs", []) if item.get("url")]


def _load_weworkremotely(session) -> list[Job]:
    feed = fetch(session, "https://weworkremotely.com/remote-jobs.rss")
    jobs = []
    for item in re.findall(r"<item>(.*?)</item>", feed, re.DOTALL):
        def field(tag: str) -> str:
            match = re.search(rf"<{tag}>(.*?)</{tag}>", item, re.DOTALL)
            return html.unescape(re.sub(r"^<!\[CDATA\[|\]\]>$", "", match.group(1).strip())) if match else ""
        company, _, title = field("title").partition(": ")  # "Affirm: Analytics Lead"
        try:
            posted = parsedate_to_datetime(field("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            posted = ""
        jobs.append(Job(
            source="WeWorkRemotely",
            title=clean(title or company),
            company=clean(company if title else ""),
            location=clean(field("region")),
            url=field("link") or field("guid"),
            posted=posted,
            description=_text(field("description")),
            contract=contract_type(field("type"), ""),
            work_mode="Télétravail",
        ))
    return [job for job in jobs if job.url]


def _load_workingnomads(session) -> list[Job]:
    """Working Nomads' list of offers, given for other sites to show (its "exposed jobs")."""
    data = fetch(session, "https://www.workingnomads.com/api/exposed_jobs/", as_json=True)
    jobs = []
    for item in data if isinstance(data, list) else []:
        place = re.sub(r"(?i)^time ?zone:\s*", "", clean(item.get("location")))
        if re.search(r"\b(?:CET|EET|CEST)\b", place) and "europe" not in place.lower():
            place = f"Europe ({place})"  # "Time zone: CET (+/- 3 hours)": open to people living in Europe
        jobs.append(Job(
            source="WorkingNomads",
            title=clean(html.unescape(item.get("title") or "")),
            company=clean(html.unescape(item.get("company_name") or "")),
            location=place,
            url=item.get("url") or "",
            posted=(item.get("pub_date") or "")[:10],
            description=_text(item.get("description")),
            work_mode="Télétravail",
        ))
    return [job for job in jobs if job.url and job.title]


def _load_cryptojobslist(session, pages: int) -> list[Job]:
    """CryptoJobsList's remote offers (crypto, web3, fintech), 25 a page, from the data inside its pages."""
    jobs = []
    for page in range(1, pages + 1):
        text = fetch(session, "https://cryptojobslist.com/remote", {"page": page} if page > 1 else None)
        script = BeautifulSoup(text, "html.parser").select_one("script#__NEXT_DATA__")
        items = (json.loads(script.string).get("props", {}).get("pageProps", {}).get("jobs") or []) if script else []
        for item in items:
            if not item.get("seoSlug") or item.get("filled") or item.get("notAJobAd"):
                continue
            pay = item.get("salary") or {}
            unit = (pay.get("unitText") or "").upper()
            sign = {"EUR": "€", "GBP": "£"}.get(pay.get("currency") or "", "$")
            salary = (_yearly(pay.get("minValue"), pay.get("maxValue"), sign) if unit == "YEAR" else
                      _monthly(pay.get("minValue"), pay.get("maxValue"), sign) if unit == "MONTH" else None)
            jobs.append(Job(
                source="CryptoJobsList",
                title=clean(html.unescape(item.get("jobTitle") or "")),
                company=clean(html.unescape(item.get("companyName") or "")),
                location=clean(item.get("jobLocation")) or "Remote",
                url=f"https://cryptojobslist.com/jobs/{item['seoSlug']}",
                posted=(item.get("publishedAt") or "")[:10],
                work_mode="Télétravail",
                contract=contract_type(" ".join(item.get("tags") or []), ""),
                salary=salary,
            ))
        if len(items) < 25:
            break
    return [job for job in jobs if job.title]


def _monthly(low, high, currency: str) -> tuple[int, int, str] | None:
    try:
        low, high = float(low or high or 0), float(high or low or 0)
    except (TypeError, ValueError):
        return None
    return (round(low), round(high), currency) if low else None


def _date_from_seconds(seconds) -> str:
    try:
        return datetime.fromtimestamp(int(seconds), timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return ""


def _yearly(low, high, currency: str) -> tuple[int, int, str] | None:
    """A yearly salary range, in gross per month."""
    try:
        low, high = float(low or high or 0), float(high or low or 0)
    except (TypeError, ValueError):
        return None
    return (round(low / 12), round(high / 12), currency) if low else None


def _text(description_html: str | None) -> str:
    return clean(BeautifulSoup(html.unescape(description_html or ""), "html.parser").get_text(" "))
