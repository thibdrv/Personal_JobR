"""Where an offer can be done from, and what its description says about where you must live.

- zone(offer): "Chypre" (in Cyprus), "Europe / monde" (remote, open to Europe or to anyone), "États-Unis",
  "France" or "Royaume-Uni" (only for people living there). From its place, its site and its work mode.
- location_warnings(text): what the posting asks that rules you out without the right to live and work in the
  USA, the UK or France ("US citizen", "no visa sponsorship", "must be based in the UK").
- us_hours(text): the US working hours it asks for ("EST hours", "overlap with Pacific time"), with the time
  difference with Cyprus.
- REMOTE_COUNTRIES: the countries whose remote offers can be kept too (Sites tab), with their names on the sites.

Standard library only: the app window uses it before the app's own packages are installed. No window needed:
tested in tests/test_zones.py.
"""
import re
from typing import NamedTuple

CYPRUS, OPEN, USA, FRANCE, UK = "Chypre", "Europe / monde", "États-Unis", "France", "Royaume-Uni"
ZONES = [CYPRUS, OPEN, USA, FRANCE, UK]

# "USA only", "Remote - US", "United States", "North America"
_USA = re.compile(r"\b(?:usa|us|united states|(?:north )?america)\b|\bu\.s\.", re.IGNORECASE)
# a place in Cyprus, in English, Greek or Turkish
_CYPRUS = re.compile(r"cyprus|chypre|κύπρο|kıbrıs|limassol|lemesos|λεμεσ|nicosia|lefkosia|λευκωσ|larnaca|larnaka|"
                     r"λάρνακ|paphos|pafos|πάφο|famagusta|ammochostos|ayia napa|paralimni|protaras|kyrenia|"
                     r"\bpyla\b|\bdali\b|idalion", re.IGNORECASE)
# a remote offer also open elsewhere: "Europe, LATAM, the U.S.", "Worldwide (US preferred)", "EMEA, UK"
_OPEN = re.compile(r"\b(?:europe|european|emea|eu|worldwide|world|anywhere|global|international|latam|apac|"
                   r"cet|eet|cyprus)\b", re.IGNORECASE)
# the sites whose offers are all in Cyprus when they don't say where, and those all in the USA (as in Site)
_CYPRUS_SITES = ("ergodotisi", "cyprusjobs", "cypruswork", "fxcareer", "kariera", "careerfinders", "emeraldzebra",
                 "eures", "workable", "eurotechjobs", "relocate")
_US_SITES = ("getit",)


class Country(NamedTuple):
    zone: str  # as in the Zone column
    himalayas: str  # its name in Himalayas' search
    jobgether: str  # its name in Jobgether's search
    words: re.Pattern  # how offers name it ("UK Only", "London", "Remote - France")


# The countries whose remote offers you can keep too, ticked in the Sites tab (key = as saved in settings.json).
# Not "Wales" or "Birmingham": New South Wales and Alabama are elsewhere.
REMOTE_COUNTRIES = {
    "france": Country(FRANCE, "France", "france", re.compile(
        r"\b(?:france|paris|lyon|marseille|toulouse|lille|bordeaux|nantes|montpellier|strasbourg)\b", re.IGNORECASE)),
    "uk": Country(UK, "United Kingdom", "united-kingdom", re.compile(
        r"\b(?:uk|united kingdom|great britain|britain|england|scotland|london|manchester|edinburgh)\b|\bu\.k\.",
        re.IGNORECASE)),
}


def mentions_usa(text: str) -> bool:
    return _USA.search(text or "") is not None


def zone(offer: dict) -> str:
    """The zone of an offer of jobs.xlsx (its Ville, Site and Mode de travail)."""
    place, mode = offer.get("Ville", "") or "", offer.get("Mode de travail", "")
    site = re.sub(r"[^a-z0-9]", "", (offer.get("Site", "") or "").lower())
    if site.startswith(_US_SITES):
        return USA
    if _CYPRUS.search(place):
        return CYPRUS
    if not _OPEN.search(place):  # only for people living in one country: "Remote - US", "UK Only", "Portugal, France"
        if mentions_usa(place):
            return USA
        for country in REMOTE_COUNTRIES.values():
            if country.words.search(place):
                return country.zone
    if site.startswith(_CYPRUS_SITES) or (not place and mode != "Télétravail"):
        return CYPRUS
    return OPEN


def _must_live_in(place: str, also: str = "") -> re.Pattern:
    """"must be based in the UK", "right to work in the UK", "UK residents only", "open to candidates in the UK"."""
    return re.compile(
        rf"\b(?:must|need to|required to|should) (?:be )?(?:located|based|reside|residing|living|live) "
        rf"(?:in|within) {place}(?!\w)|\b(?:authori[sz]ed|eligible|legally able|right) to work in {place}(?!\w)|"
        rf"\b{place}[- ]based (?:candidates|applicants|residents) only\b|\b{place} residents only\b|"
        rf"\bopen (?:only )?to (?:candidates|applicants|residents) (?:in|of) {place}(?!\w)" + also, re.IGNORECASE)


# What rules you out without the right to live and work in a country: (what the posting says, the badge in the sheet)
_WARNINGS = [
    (re.compile(r"\b(?:u\.?s\.? citizens?(?:hip)?|united states citizens?(?:hip)?|citizenship (?:is )?required|"
                r"security clearance|clearance (?:is )?required|(?:active|current) (?:secret|top secret|ts/sci)|"
                r"green card holders?)\b", re.IGNORECASE),
     "Nationalité américaine exigée"),
    (re.compile(r"\b(?:no|without) (?:visa |work |h-?1b )?sponsorship\b|"
                r"\b(?:not|unable to|cannot|can't|won't|will not|do not|does not|doesn't)\s+(?:\w+\s+){0,3}"
                r"sponsor(?:ship)?\b|\bsponsorship (?:is )?not (?:available|offered|provided)", re.IGNORECASE),
     "Pas de visa proposé"),
    (_must_live_in(r"(?:the )?(?:u\.?s\.?a?|united states)"), "Il faut vivre et pouvoir travailler aux USA"),
    (_must_live_in(r"(?:the )?(?:uk|u\.k\.|united kingdom|great britain)"),
     "Il faut vivre et pouvoir travailler au Royaume-Uni"),
    (_must_live_in(r"france", r"|\b(?:résider|résident|résidente|basée?|domiciliée?|habiter|vivre) en france\b"),
     "Il faut vivre en France"),
]

WARNING_BADGES = [badge for _pattern, badge in _WARNINGS]  # shown translated


def location_warnings(text: str) -> list[str]:
    """The badges for what the posting asks (in French, as the app works inside), most serious first."""
    return [badge for pattern, badge in _WARNINGS if pattern.search(text or "")]


# US working hours: the zone (its short names, in capitals, and its long name), the city shown, and the time
# difference with Cyprus in winter (one hour less a few weeks a year, when the clocks don't change the same day)
_HOURS = [("E[SD]?T", "Eastern", "New York", 7), ("C[SD]?T", "Central", "Chicago", 8),
          ("M[SD]?T", "Mountain", "Denver", 9), ("P[SD]?T", "Pacific", "Californie", 10)]
HOUR_CITIES = [city for _short, _long, city, _gap in _HOURS]  # shown translated
# "EST hours", "9am-5pm PST", "overlap with Eastern time", "Pacific time zone"
_NEAR = r"(?:hours?|time ?zones?|time|working|business|overlap|shift|availability|available|\d)"


def us_hours(text: str) -> tuple[str, int] | None:
    """The US working hours the posting asks for: (city, hours of difference with Cyprus), ("", 7) for "US business
    hours" without a zone, None when it asks for none."""
    text = text or ""
    for short, long, city, gap in _HOURS:
        # the short names in capitals only ("ET" is no word in English, "et" is French), next to an hour word
        if (re.search(rf"{_NEAR}[^.\n]{{0,25}}\b{short}\b|\b{short}\b[^.\n]{{0,25}}{_NEAR}", text)
                or re.search(rf"\b{long} (?:standard |daylight )?time\b", text, re.IGNORECASE)):
            return city, gap
    if re.search(r"\b(?:us|u\.s\.|american) (?:business |working )?hours\b|\bus time ?zones?\b", text,
                 re.IGNORECASE):
        return "", 7
    return None
