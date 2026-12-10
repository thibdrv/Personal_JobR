"""The health of each site at the last search, shown under its name in the Sites tab, and what to do about it.

retrieve_jobs.site_health writes it to .cache/history.json ("health"), one record per site:
{"date", "state", "found", "kept", "errors", "tasks", "before", "error", "cause", "code", "last_ok"}.
What the Sites tab makes of it (describe), from the most to the least worrying:
- fix: the site changed (it answers, but not as its code expects, or it gives nothing while it gave offers):
  its code in sources/ must be adapted;
- blocked: it refuses programs now (HTTP 403, an anti-robot check): it can't be read any more, untick it
  (getting round a block is not allowed, so there is nothing to fix in the code);
- down: it didn't answer (down, too slow): most likely for a while only, nothing to fix;
- ok: it gave offers; empty: it answered but had none for your searches (normal for a small site);
- never: not read yet (unticked, or no search since it was added).
No window needed: tested in tests/test_ux.py.
"""
import json
from datetime import date, datetime

from i18n import _

VERDICTS = ("fix", "blocked", "down", "ok", "empty", "never")
# The dot and its text: light theme, dark theme
COLORS = {"ok": ("#2e7d32", "#7bd88f"), "fix": ("#a85d00", "#ffcc80"), "blocked": ("#c62828", "#ff8a80"),
          "down": ("#c62828", "#ff8a80"), "empty": ("#7a7a7a", "#a8a8a8"), "never": ("#7a7a7a", "#a8a8a8")}
# The counts at the top of the tab: which verdicts each one gathers
SUMMARY = (("ok", ("ok", "empty")), ("fix", ("fix",)), ("blocked", ("blocked",)), ("down", ("down",)))
PROBLEMS = ("fix", "blocked")  # what can't be read any more: said on the Sites tab's title too


def load(history_file) -> dict[str, dict]:
    """Each site's record. Before the first search that writes them, what the history already knows:
    the offers of the site's last search without error."""
    try:
        history = json.loads(history_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    records = {name: {"state": "ok" if site.get("found") else "empty", "found": site.get("found", 0), "date": ""}
               for name, site in history.get("sites", {}).items()}
    records.update(history.get("health", {}))
    return records


def when(stamp: str, today: date | None = None) -> str:
    """"aujourd'hui", "hier", "il y a 3 j"; "" when the record has no date."""
    try:
        day = datetime.fromisoformat(stamp).date()
    except (TypeError, ValueError):
        return ""
    days = ((today or date.today()) - day).days
    if days <= 0:
        return _("aujourd'hui")
    if days == 1:
        return _("hier")
    return _("il y a {days} j").format(days=days)


def describe(record: dict | None, today: date | None = None) -> tuple[str, str, str]:
    """(verdict, the short line under the site, what it means and what to do, shown with the pointer on it)."""
    never = ("never", _("pas encore lu"), _("Ce site n'a pas encore été lu par une recherche."))
    if not record:
        return never
    state, cause = record.get("state", "never"), record.get("cause", "")
    found, errors, tasks = record.get("found", 0), record.get("errors", 0), record.get("tasks", 0)
    code = record.get("code") or _("le dossier sources")
    if state == "ok":
        verdict, line = "ok", _("1 offre lue") if found == 1 else _("{count} offres lues").format(count=found)
        tip = _("Tout va bien : le site a répondu et donné des offres.")
    elif state == "empty":
        verdict, line = "empty", _("aucune offre")
        tip = _("Le site a répondu, mais n'avait aucune offre pour tes recherches. C'est normal pour un petit site.")
    elif state == "changed":
        verdict, line = "fix", _("aucune offre : code à vérifier")
        tip = _("Il en donnait {count} la fois d'avant : il a sans doute changé sa présentation, et le code qui le "
                "lit ({file}) est à adapter. Vérifie d'abord sur le site qu'il a encore des offres.").format(
                    count=record.get("before", 0), file=code)
    elif state in ("partial", "down") and cause == "code":
        verdict, line = "fix", _("a changé : code à corriger")
        tip = _("Le site répond, mais plus comme le code l'attend (une adresse ou une page qui a changé) : le code "
                "qui le lit ({file}) est à adapter.").format(file=code)
        if state == "partial":
            tip += "\n" + _("{errors} recherche(s) sur {tasks} en erreur ; les autres ont donné {count} offre(s).") \
                .format(errors=errors, tasks=tasks, count=found)
    elif state == "partial":
        verdict, line = "down", _("{errors} recherche(s) sur {tasks} en erreur").format(errors=errors, tasks=tasks)
        tip = _("Une partie des recherches a échoué ; les autres ont donné {count} offre(s). Sans doute passager : "
                "rien à corriger.").format(count=found)
    elif state == "down" and cause == "blocked":
        verdict, line = "blocked", _("bloque l'application")
        tip = _("Le site refuse maintenant les programmes : on ne peut plus le lire. Décoche-le. Il n'y a rien à "
                "corriger dans le code : contourner un blocage n'est pas permis.")
    elif state == "down":
        verdict, line = "down", _("ne répond pas")
        tip = _("Le site est en panne ou trop lent : sans doute passager, rien à corriger. Si cela dure plusieurs "
                "jours, décoche-le.")
    else:
        return never
    if verdict in ("fix", "blocked", "down") and record.get("last_ok") and state != "changed":
        tip += "\n" + _("Dernière lecture réussie : {when}.").format(when=when(record["last_ok"], today))
    if record.get("error") and state in ("partial", "down"):
        tip += "\n" + _("Erreur : {error}").format(error=record["error"])
    stamp = when(record.get("date", ""), today)
    return verdict, f"{line} · {stamp}" if stamp else line, tip


def groups(records: dict[str, dict], names: list[str]) -> dict[str, list[str]]:
    """The sites behind each count at the top (SUMMARY), in the order given; the ones never read are left out."""
    verdicts = {name: describe(records.get(name))[0] for name in names}
    return {key: [name for name in names if verdicts[name] in group] for key, group in SUMMARY}


def summary(records: dict[str, dict], names: list[str]) -> dict[str, int]:
    """How many of these sites are fine, to fix, blocked or down (the ones never read are not counted)."""
    return {key: len(sites) for key, sites in groups(records, names).items()}
