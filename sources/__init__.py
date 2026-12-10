"""Every job site the app can read, by the name used in settings.json."""
from . import andorra, cyprus_sites, eures, international, remote_boards, usa_sites
from .companies import company_jobs

SOURCES = {
    "ergodotisi": cyprus_sites.ergodotisi,
    "cyprusjobs": cyprus_sites.cyprusjobs,
    "cypruswork": cyprus_sites.cypruswork,
    "fxcareer": cyprus_sites.fxcareer,
    "kariera": cyprus_sites.kariera,
    "eures": eures.eures,
    "workable": international.workable,
    "djinni": international.djinni,
    "himalayas": remote_boards.himalayas,
    "weworkremotely": remote_boards.weworkremotely,
    "remoteok": remote_boards.remoteok,
    "jobicy": remote_boards.jobicy,
    "remotive": remote_boards.remotive,
    "workingnomads": remote_boards.workingnomads,
    "cryptojobslist": remote_boards.cryptojobslist,
    "jobgether": remote_boards.jobgether,
    "getit": usa_sites.getit,
    "treballandorra": andorra.treballandorra,
    "workableandorra": andorra.workable_andorra,
    "andorratools": andorra.andorratools,
    "turijobs": andorra.turijobs,
}

# Sites read in full (by category, not by search): called once per run, each offer's search is its category there.
BROWSE_SOURCES = {
    "careerfinders": cyprus_sites.careerfinders,
    "emeraldzebra": cyprus_sites.emeraldzebra,
    "relocate": international.relocate,
    "eurotechjobs": international.eurotechjobs,
}

# The careers pages of the companies in the settings: read once per company.
COMPANY_SOURCE = "companies"

# Remote-work boards: their offers are not tied to a city, so the city filter skips them.
# Djinni also lists offers in a Cypriot office, but most are remote: it checks the places itself.
REMOTE_SOURCES = {"remotive", "remoteok", "jobicy", "weworkremotely", "himalayas", "djinni", "workingnomads",
                  "cryptojobslist", "jobgether", "getit"}

# Sites in the United States: "Lieux exclus" (made for Cyprus offers that are in fact abroad) is not used there,
# as "Atlanta, Georgia" is not the country.
US_SOURCES = {"getit"}

# Sites in Andorra: their offers are there, so the cities you chose (in Cyprus) don't apply to them.
ANDORRA_SOURCES = {"treballandorra", "workableandorra", "andorratools", "turijobs"}

__all__ = ["SOURCES", "BROWSE_SOURCES", "COMPANY_SOURCE", "REMOTE_SOURCES", "US_SOURCES", "ANDORRA_SOURCES",
           "company_jobs"]
