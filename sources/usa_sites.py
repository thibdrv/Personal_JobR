"""Job sites in the United States: get.it, read through its RSS feed (made for other programs to read).

get.it gathers offers from many employers and job boards. Its links count a paid click each time they are
opened, so the app never opens them itself (see common.CLICK_LINKS): only you do, from the Results tab.
"""
import html
import re
from email.utils import parsedate_to_datetime

from .common import Job, Settings, clean, fetch, title_matches

_ITEM = re.compile(r"<item>(.*?)</item>", re.DOTALL)


def getit(session, keyword: str, settings: Settings) -> list[Job]:
    """get.it's remote offers for one search: 25 for each page of the settings."""
    feed = fetch(session, "https://www.get.it/rss",
                 {"search": keyword, "remote": "true", "limit": 25 * settings.max_pages})
    jobs = [_job(item) for item in _ITEM.findall(feed)]
    return [job for job in jobs if job.url and job.title and title_matches(job.title, keyword)]


def _job(item: str) -> Job:
    def field(tag: str) -> str:
        match = re.search(rf"<{tag}>(.*?)</{tag}>", item, re.DOTALL)
        return re.sub(r"^<!\[CDATA\[|\]\]>$", "", match.group(1).strip()) if match else ""

    # the description: <p>company</p><p>place</p><p>the start of the posting...</p>
    parts = [clean(html.unescape(re.sub(r"<[^>]+>", " ", part)))
             for part in re.findall(r"<p>(.*?)</p>", field("description"), re.DOTALL)]
    company, place = (parts + ["", ""])[:2]
    place = place.strip(" ,")
    if re.search(r", [A-Z]{2}$", place):
        place += ", USA"  # "Tulsa, OK": a state of the USA
    try:
        posted = parsedate_to_datetime(field("pubDate")).date().isoformat()
    except (TypeError, ValueError):
        posted = ""
    return Job(
        source="get.it",
        title=clean(html.unescape(field("title"))),
        company=company,
        location=place or "United States",
        url=html.unescape(field("link")),
        posted=posted,
        description=" ".join(parts[2:]),
        work_mode="Télétravail",
    )
