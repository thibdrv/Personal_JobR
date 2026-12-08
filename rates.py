"""Exchange rates, to compare salaries in dollars and pounds with those in euros.

Each search fetches the rates of the day published by the European Central Bank (a public file, made to be read
by programs) and keeps them in .cache/rates.json. The app only reads that file: it never goes online for this.
Until a first search, or when the bank can't be reached, approximate rates are used.

Standard library only: the app window uses it before the app's own packages are installed.
"""
import json
import re
import urllib.request
from datetime import date

from settings import APP_DIR, write_safely

RATES_FILE = APP_DIR / ".cache" / "rates.json"
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
# Units of each currency for 1 €: a rough value, until the first search gets the real rates of the day
APPROXIMATE = {"USD": 1.10, "GBP": 0.86}
SIGNS = {"$": "USD", "£": "GBP"}
_cache: dict = {}


def rates() -> dict:
    """{"USD": 1.08, "GBP": 0.85, "date": "2026-12-07"}: the latest rates fetched, or the approximate ones."""
    try:
        stamp = RATES_FILE.stat().st_mtime
    except OSError:
        return {**APPROXIMATE, "date": ""}
    if _cache.get("stamp") != stamp:
        try:
            saved = json.loads(RATES_FILE.read_text(encoding="utf-8"))
            found = {code: float(saved[code]) for code in APPROXIMATE if float(saved.get(code) or 0) > 0}
        except (OSError, ValueError, TypeError):
            found, saved = {}, {}
        _cache.update(stamp=stamp, rates={**APPROXIMATE, **found, "date": str(saved.get("date", ""))})
    return _cache["rates"]


def to_euros(amount: float, sign: str) -> float:
    """An amount in €, $ or £, in euros."""
    code = SIGNS.get(sign)
    return amount / rates()[code] if code else amount


def update(timeout: float = 15) -> bool:
    """Fetches the day's rates (at each search). False when the bank could not be reached: the last ones stay."""
    try:
        request = urllib.request.Request(ECB_URL, headers={"User-Agent": "RetrieveJob"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            xml = response.read().decode("utf-8", "replace")
    except OSError:
        return False
    found = {code: float(rate) for code, rate in re.findall(r"currency=['\"](\w{3})['\"]\s+rate=['\"]([\d.]+)['\"]", xml)
             if code in APPROXIMATE}
    day = re.search(r"time=['\"](\d{4}-\d{2}-\d{2})['\"]", xml)
    if len(found) != len(APPROXIMATE):
        return False
    try:
        write_safely(RATES_FILE, json.dumps({**found, "date": day.group(1) if day else date.today().isoformat()}))
    except OSError:
        return False
    return True
