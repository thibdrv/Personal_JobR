"""The Results tab: the table of offers, its filters, an offer's details, notes and status."""
import re
import sys
import threading
import time
import tkinter as tk
import unicodedata
import webbrowser
from tkinter import messagebox, simpledialog, ttk

import desktop
import settings as app_settings
import zones
from i18n import _, to_french, value
from window import memory
from window.cell_badges import COLUMNS as BADGE_COLUMNS
from window.cell_badges import SCORE_COLORS, CellBadges, badge_colors, reference_score, score_level
from window.common import (ALL, CATEGORY_DOTS, EXCEL_FILE, EXPIRED, KEY, MENU_KEY, NO_STATUS, NOT_STATED,
                           STATUS_COLORS, STATUSES, TABLE_COLUMNS, TITLE, TRANSLATED_COLUMNS, Tooltip, marker)
from window.offer_text import format_description, heading_lines, salary_comparison
from window.stats_view import StatsView

# The badges of the offer sheet: background and text, light and dark (the status badges take the status colour)
BADGES = {"light": {"plain": ("#ecebe6", "#2b2b2b"), "new": ("#fff1a8", "#4d3f00"), "republished": ("#ece0fa", "#4f2580"),
                    "expired": ("#e4e4e4", "#5f5f5f"), "zone": ("#dcebfb", "#174a87")},
          "dark": {"plain": ("#34342f", "#e8e7e2"), "new": ("#5a4a00", "#fff4c2"), "republished": ("#40305a", "#eadcff"),
                   "expired": ("#3a3a3a", "#bdbdbd"), "zone": ("#1f3a5c", "#d6e7ff")}}
# The line under the badges about working for the USA: red for what rules you out, amber for the hours alone
US_LINE = {"light": ("#b42318", "#8a5300"), "dark": ("#ff8a80", "#ffcc80")}

# The filters under the search box: column, name shown, width of the list
FILTERED_COLUMNS = (("Zone", "Zone", 13), ("Ville", "Ville", 16), ("Expérience", "Expérience", 10),
                    ("Site", "Site", 11), ("Mode de travail", "Mode", 9), ("Contrat", "Contrat", 11))
UNSTATED = "non précisé"  # what jobs.xlsx holds when an offer gives no experience: the same as nothing
# The places of the City filter: one name for the ways the sites write the same place
PLACE_NAMES = {"larnaka": "Larnaca", "lemesos": "Limassol", "lefkosia": "Nicosia", "pafos": "Paphos",
               "usa": "United States", "u.s.": "United States", "us": "United States", "us only": "United States",
               "uk": "United Kingdom", "eu": "European Union", "anywhere": "Worldwide",
               "anywhere in the world": "Worldwide"}
CYPRUS_CITIES = {"Limassol", "Nicosia", "Larnaca", "Paphos", "Famagusta", "Ayia Napa", "Paralimni", "Kyrenia"}
UNDO_STEPS = 20  # changes of status or note that Ctrl+Z (Cmd+Z on a Mac) can take back


def app_module_started() -> float:
    """When the app started (app.STARTED); now if it was started another way (the tests)."""
    main = sys.modules.get("app") or sys.modules.get("__main__")
    return getattr(main, "STARTED", time.monotonic())


def places(city: str) -> list[str]:
    """The places a City cell names, each once: "Nicosia, Limassol, Cyprus" -> Nicosia, Limassol, Cyprus.
    "(Full Remote)" and the like go, and the other spellings of a place take one name (Larnaka -> Larnaca)."""
    found = []
    for part in re.split(r"[,;/|]", city or ""):
        part = re.sub(r"\s*\((?:full|hybrid)?\s*remote\)", "", part.strip(), flags=re.I).strip()
        part = PLACE_NAMES.get(part.lower(), part)
        if part and part not in found:
            found.append(part)
    # a city of Cyprus or a US state also counts for its country: "Limassol" shows with Cyprus too
    if any(place in CYPRUS_CITIES for place in found) and "Cyprus" not in found:
        found.append("Cyprus")
    if any(place.endswith("(USA)") for place in found) and "United States" not in found:
        found.append("United States")
    return found


def fold(text: str) -> str:
    """Lower case, without accents: "Développeur" and "developpeur" are the same for the search."""
    return "".join(char for char in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(char))


def parse_search(text: str) -> tuple[list[str], list[str]]:
    """The words of the search box (folded): those an offer must have, and those it must not have.
    data analyst: both words; "data analyst": these two words together; -senior: without "senior"."""
    wanted, unwanted = [], []
    for match in re.finditer(r'(-?)"([^"]*)"?|(\S+)', text):
        minus, phrase, word = match.groups()
        if word is not None:
            minus, phrase = ("-", word[1:]) if word.startswith("-") and len(word) > 1 else ("", word)
        phrase = fold(" ".join(phrase.split()))
        if phrase:
            (unwanted if minus else wanted).append(phrase)
    return wanted, unwanted


# The letters a searched word also finds with an accent, to light them in the description
_ACCENTED = {"a": "aàáâãäå", "c": "cç", "e": "eéèêë", "i": "iìíîï", "n": "nñ", "o": "oòóôõöø", "u": "uùúûü",
             "y": "yýÿ"}


def search_pattern(phrase: str) -> str:
    """A Tk regular expression that finds a folded phrase whatever its accents and spaces: "developpeur web"
    lights "Développeur  web"."""
    parts = []
    for char in phrase:
        if char.isspace():
            parts.append(r"\s+")
        elif char in _ACCENTED:
            parts.append(f"[{_ACCENTED[char]}]")
        elif char.isalnum():
            parts.append(char)
        else:
            parts.append("\\" + char)
    return "".join(parts)


def place_choices(cities: list[str]) -> list[str]:
    """The places of the City filter: the most frequent first, then by name."""
    counts: dict[str, int] = {}
    for city in cities:
        for place in places(city):
            counts[place] = counts.get(place, 0) + 1
    return sorted(counts, key=lambda place: (-counts[place], place.lower()))


def experience_order(shown: str) -> tuple:
    """Experience choices in a sensible order: junior, then 0+, 1+, 2+ years..."""
    match = re.match(r"(\d+)\+", shown)
    return (1, int(match.group(1)), shown) if match else (0, 0, shown)


def offer_count(shown: int, total: int) -> str:
    """The count above "Tout afficher": "12 / 340 offres" when filters hide some, else "340 offres"."""
    if shown != total:
        return _("{shown} / {total} offres").format(shown=shown, total=total)
    return _("1 offre") if total == 1 else _("{count} offres").format(count=total)


class ResultsTab:
    """The Results tab of the app window. Part of App (app.py), so it shares its attributes."""

    def _build_results(self, tab: ttk.Frame) -> None:
        tools = ttk.Frame(tab)
        tools.pack(fill="x", pady=(0, 8))
        self.filter_category = tk.StringVar(value=_(ALL))
        self.filter_status = tk.StringVar(value=_(ALL))
        self.filter_text = tk.StringVar()
        self.only_new = tk.BooleanVar()
        self.hide_expired = tk.BooleanVar(value=True)
        self.search_descriptions = tk.BooleanVar(value=True)
        self.undo_steps: list[tuple[str, dict[str, tuple[str, str]]]] = []  # (column, link -> (value, date))
        self.markers: dict[tuple, tk.PhotoImage] = {}  # dot and badge pictures, made once each
        self.lower_descriptions: dict[str, str] = {}
        self.category_colors: dict[str, str] = {}
        self.quiet_filters = False  # set while several filters change at once (a view): one redraw at the end
        ttk.Label(tools, text=_("Catégorie")).pack(side="left")
        self.category_box = ttk.Combobox(tools, textvariable=self.filter_category, state="readonly", width=15)
        self.category_box.pack(side="left", padx=(4, 10))
        ttk.Label(tools, text=_("Statut")).pack(side="left")
        ttk.Combobox(tools, textvariable=self.filter_status, state="readonly", width=11,
                     values=[_(ALL), _(NO_STATUS)] + [value(status) for status in STATUSES]).pack(
            side="left", padx=(4, 10))
        ttk.Label(tools, text=_("Rechercher")).pack(side="left")
        self.search_entry = ttk.Entry(tools, textvariable=self.filter_text, width=18)
        self.search_entry.pack(side="left", padx=(4, 6))
        self.search_entry.bind("<Escape>", lambda e: self.filter_text.set(""))
        Tooltip(self.search_entry, _("Plusieurs mots : les offres qui ont tous ces mots.\n« \"data analyst\" » : "
                                     "ces mots ensemble.\n« -senior » : sans ce mot.\nLes accents ne comptent pas."))
        for letter in ("f", "F"):  # Ctrl+F (Cmd+F on a Mac): to the search box
            self.root.bind(f"<{KEY}-{letter}>", lambda e: self._go_to_search())
        ttk.Checkbutton(tools, text=_("aussi dans les descriptions"), variable=self.search_descriptions,
                        command=self._show_offers).pack(side="left")
        self.top_count = ttk.Label(tools, text="", font="RJSection")  # the offers the filters let through
        self.top_count.pack(side="right")
        more = ttk.Frame(tab)
        more.pack(fill="x", pady=(0, 8))
        self.column_filters = {}  # column -> (variable, combobox): Zone, Ville, Expérience, Site, Mode, Contrat
        for column, label, width in FILTERED_COLUMNS:
            ttk.Label(more, text=_(label)).pack(side="left")
            variable = tk.StringVar(value=_(ALL))
            box = ttk.Combobox(more, textvariable=variable, state="readonly", width=width)
            box.pack(side="left", padx=(4, 8))
            self.column_filters[column] = (variable, box)
        options = ttk.Frame(tab)
        options.pack(fill="x", pady=(0, 8))
        ttk.Checkbutton(options, text=_("Nouvelles seulement"), variable=self.only_new,
                        command=self._show_offers).pack(side="left")
        ttk.Checkbutton(options, text=_("Masquer les expirées"), variable=self.hide_expired,
                        command=self._show_offers).pack(side="left", padx=(8, 0))
        ttk.Button(options, text=_("Tout afficher"), command=self._clear_filters).pack(side="right")
        views_button = ttk.Menubutton(options, text=_("Vues"))
        views_button.configure(menu=self._views_menu(views_button))
        views_button.pack(side="right", padx=(0, 8))
        for variable in (self.filter_category, self.filter_status, self.filter_text,
                         *(variable for variable, _box in self.column_filters.values())):
            variable.trace_add("write", lambda *args: None if self.quiet_filters else self._show_offers())

        self.chips = ttk.Frame(tab)  # the filters on, one label each: a click takes one away
        actions = ttk.Frame(tab)
        actions.pack(side="bottom", fill="x", pady=(6, 0))
        panes = ttk.PanedWindow(tab, orient="vertical")
        panes.pack(fill="both", expand=True)
        self.results_panes = panes
        table_box = ttk.Frame(panes)
        details_box = ttk.Frame(panes, padding=(0, 6, 0, 0))
        panes.add(table_box, weight=3)
        panes.add(details_box, weight=2)

        self.table = ttk.Treeview(table_box, columns=list(TABLE_COLUMNS), show="tree headings",
                                  selectmode="extended")
        self.table.column("#0", width=42, minwidth=42, stretch=False)  # the category dot and the status badge
        for column, (heading, width) in TABLE_COLUMNS.items():
            self.table.heading(column, text=_(heading), command=lambda c=column: self._sort_by(c))
            self.table.column(column, width=width, minwidth=40, stretch=column == "Titre",
                              anchor="center" if column == "Score" else "w")
        scroll_y = ttk.Scrollbar(table_box, orient="vertical", command=self.table.yview)
        scroll_x = ttk.Scrollbar(table_box, orient="horizontal", command=self.table.xview)
        # the badges of Score, Zone, Contrat and Mode go over the cells: drawn again when the table scrolls
        self.best_score = 0
        self.badges = CellBadges(self.table, BADGE_COLUMNS, self._badge, self.open_offers)
        self.table.configure(yscrollcommand=lambda *view: (scroll_y.set(*view), self.badges.refresh()),
                             xscrollcommand=lambda *view: (scroll_x.set(*view), self.badges.refresh()))
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        self.table.pack(side="left", fill="both", expand=True)
        # shown over the table when it has no row: why, and what to do (filled by _show_empty)
        self.empty_panel = ttk.Frame(table_box, padding=18, style="Empty.TFrame")
        self.empty_title = ttk.Label(self.empty_panel, font="RJSection", style="Empty.TLabel")
        self.empty_title.pack()
        self.empty_text = ttk.Label(self.empty_panel, style="Empty.TLabel", wraplength=460, justify="center")
        self.empty_text.pack(pady=(4, 10))
        self.empty_buttons = ttk.Frame(self.empty_panel, style="Empty.TFrame")
        self.empty_buttons.pack()
        self.table.bind("<Double-1>", lambda e: self.open_offers())
        self.table.bind("<Return>", lambda e: self.open_offers())
        self.table.bind("<<TreeviewSelect>>", lambda e: self._show_details())
        self.table.bind("<Button-3>", self._offer_menu)  # right-click
        # Keys on the table: 1 to 5 give a status to the offers selected, 0 takes it away, Delete: not interested
        for number, status in enumerate(STATUSES, start=1):
            for key in (f"<Key-{number}>", f"<KP_{number}>"):
                self.table.bind(key, lambda e, s=status: self.set_status(s))
        for key in ("<Key-0>", "<KP_0>"):
            self.table.bind(key, lambda e: self.set_status(""))
        self.table.bind("<Delete>", lambda e: self.set_status("Pas intéressé"))

        sheet = ttk.Frame(details_box)  # the offer sheet: title, company and city, badges, salary, dates
        sheet.pack(fill="x")
        heading = ttk.Frame(sheet)
        heading.pack(fill="x")
        self.sheet_title = ttk.Label(heading, font="RJSection", cursor="hand2")
        self.sheet_title.pack(side="left", fill="x", expand=True)
        self.sheet_title.bind("<Button-1>", lambda e: self.open_offers() if len(self._selected()) == 1 else None)
        ttk.Button(heading, text=_("Copier le lien"), command=self.copy_links).pack(side="right")
        self.sheet_place = ttk.Label(sheet, style="Hint.TLabel")
        self.sheet_place.pack(anchor="w")
        self.sheet_badges = tk.Frame(sheet)
        self.sheet_badges.pack(fill="x", pady=(4, 2))
        self.sheet_us = ttk.Label(sheet, wraplength=1000)  # shown only when the posting says something about it
        self.sheet_us.bind("<Configure>", lambda e: self.sheet_us.configure(wraplength=max(300, e.width)))
        self.sheet_salary = ttk.Label(sheet)
        self.sheet_salary.pack(anchor="w")
        self.sheet_dates = ttk.Label(sheet, style="Hint.TLabel", wraplength=1000)
        self.sheet_dates.pack(anchor="w", fill="x")
        notes = ttk.Frame(details_box)
        notes.pack(fill="x", pady=(4, 4))
        self.notes = tk.StringVar()
        ttk.Label(notes, text=_("Notes")).pack(side="left")
        self.notes_entry = ttk.Entry(notes, textvariable=self.notes)
        self.notes_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.notes_entry.bind("<Return>", lambda e: self.save_notes())
        ttk.Button(notes, text=_("Enregistrer la note"), command=self.save_notes).pack(side="left")
        self.load_button = ttk.Button(notes, text=_("Charger la description"), command=self.load_description)
        self.load_button.pack(side="left", padx=(6, 0))
        text_box = ttk.Frame(details_box)
        text_box.pack(fill="both", expand=True)
        self.description = tk.Text(text_box, height=6, wrap="word", state="disabled", relief="flat", borderwidth=8,
                                   font="RJText")
        scroll = ttk.Scrollbar(text_box, command=self.description.yview)
        self.description.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.description.pack(side="left", fill="both", expand=True)

        ttk.Button(actions, text=_("Ouvrir l'offre"), command=self.open_offers, style="Accent.TButton").pack(
            side="left")
        status_button = ttk.Menubutton(actions, text=_("Statut"))
        status_button.configure(menu=self._status_menu(status_button))
        status_button.pack(side="left", padx=(8, 0))
        ttk.Button(actions, text=_("Annuler"), command=self.undo).pack(side="left", padx=(8, 0))
        self.root.bind(f"<{KEY}-z>", self._undo_key)
        self.root.bind(f"<{KEY}-Z>", self._undo_key)
        ttk.Button(actions, text=_("Ouvrir dans Excel"), command=self.open_results).pack(side="right")
        self.count_label = ttk.Label(actions, text="", style="Hint.TLabel")
        self.count_label.pack(side="right", padx=10)

    def load_offers(self, then=None) -> None:
        """Reads jobs.xlsx in the background (after any change still being saved), then shows it; then() after."""
        if not self.ready:
            self.count_label.configure(text=_("Les résultats s'afficheront ici une fois l'installation terminée."))
            return
        self.loads += 1
        number = self.loads
        if then:
            self.after_load = then
        self.count_label.configure(text=_("Chargement des offres…"))

        def read() -> tuple:
            import results_file
            offers = results_file.read_rows(with_new=True)
            for offer in offers:  # worked out again: older files have no Zone, and its rules may have improved
                offer["Zone"] = zones.zone(offer)
            order = results_file.category_order([c["name"] for c in app_settings.load()["categories"]], offers)
            return offers, results_file.descriptions(), order

        def done(result: tuple) -> None:
            if number == self.loads:  # else a newer reading is coming
                self.loaded = number
                self._offers_read(*result)
                after, self.after_load = self.after_load, None
                if after:
                    after()

        def failed(error: Exception) -> None:
            if number != self.loads:
                return
            self.loaded, self.after_load = number, None
            self.offers = []
            self.offers_version += 1
            self._show_offers()
            self.count_label.configure(
                text=_("jobs.xlsx est ouvert ailleurs : ferme-le puis appuie sur F5.") if isinstance(
                    error, PermissionError) else _("Impossible de lire jobs.xlsx ({error}).").format(error=error))

        self.files.add(read, done, failed)

    def _offers_read(self, offers: list[dict], descriptions: dict[str, str], order: list[str]) -> None:
        keep = self.table.selection()
        self.offers, self.descriptions, self.lower_descriptions = offers, descriptions, {}
        self.best_score = reference_score([offer.get("Score", "") for offer in offers])
        self.offers_version += 1
        self.category_colors = {name: CATEGORY_DOTS[index % len(CATEGORY_DOTS)] for index, name in enumerate(order)}
        categories = sorted({value(offer.get("Catégorie", "")) for offer in self.offers} - {""})
        self.category_box.configure(values=[_(ALL)] + categories)
        if self.filter_category.get() not in [_(ALL)] + categories:
            self.filter_category.set(_(ALL))
        for column, (variable, box) in self.column_filters.items():
            if column == "Ville":
                found = place_choices([offer.get("Ville", "") for offer in self.offers])
            else:
                found = sorted({self._filter_value(offer, column) for offer in self.offers} - {""},
                               key=experience_order if column == "Expérience" else None)
            choices = [_(ALL), *found, _(NOT_STATED)]
            box.configure(values=choices)
            if variable.get() not in choices:
                variable.set(_(ALL))
        self._show_offers()
        self.table.selection_set([iid for iid in keep if self.table.exists(iid)])
        self._show_stats()
        if not self.start_noted:
            self.start_noted = True
            self.root.after_idle(lambda: self.watchdog.note(
                f"start: {time.monotonic() - app_module_started():.1f} s until the {len(self.offers)} offers showed"))

    def _visible_offers(self, skip: str = "") -> list[int]:
        """Positions in self.offers of the offers that pass the filters, in the chosen order.
        skip: one filter left out (a key of _active_filters), to know how many offers it hides; not sorted then."""
        category, status = self.filter_category.get(), self.filter_status.get()
        statuses = {value(name): name for name in STATUSES}
        wanted, unwanted = parse_search(self.filter_text.get())
        offers = []
        for index, offer in enumerate(self.offers):
            if skip != "category" and category != _(ALL) and value(offer.get("Catégorie", "")) != category:
                continue
            if skip != "status" and status == _(NO_STATUS) and offer.get("Statut"):
                continue
            if skip != "status" and status in statuses and offer.get("Statut") != statuses[status]:
                continue
            if skip != "new" and self.only_new.get() and not offer.get("_new"):
                continue
            if any(skip != column and variable.get() != _(ALL) and not self._passes(offer, column, variable.get())
                   for column, (variable, _box) in self.column_filters.items()):
                continue
            if skip != "expired" and self.hide_expired.get() and offer.get("En ligne") == EXPIRED:
                continue
            if skip != "text" and (wanted or unwanted):
                text = fold(" ".join(str(text) for key, text in offer.items() if key != "Description"))
                if self.search_descriptions.get():
                    text += " " + self._lower_description(offer)
                if not all(word in text for word in wanted) or any(word in text for word in unwanted):
                    continue
            offers.append(index)
        column, descending = self.sort
        if column and not skip:
            def key(index):
                text = self.offers[index].get(column, "")
                return (0, int(text), "") if column == "Score" and str(text).isdigit() else (1, 0, str(text).lower())
            offers.sort(key=key, reverse=descending)
        return offers

    @staticmethod
    def _filter_value(offer: dict, column: str) -> str:
        """What a column filter compares, in the language shown; "" when the offer doesn't say."""
        text = offer.get(column, "")
        return "" if not text or text == UNSTATED else value(text)

    def _passes(self, offer: dict, column: str, chosen: str) -> bool:
        """Whether an offer passes the filter of a column set to chosen (not "Toutes")."""
        if column == "Ville":
            found = places(offer.get("Ville", ""))
            return chosen in found if found else chosen == _(NOT_STATED)
        return (self._filter_value(offer, column) or _(NOT_STATED)) == chosen

    def _row(self, offer: dict) -> dict:
        """What a table row shows for an offer: colours (tags), dot and badge, the columns."""
        tags = ["new"] if offer.get("_new") else [f"status{STATUSES.index(offer['Statut'])}"] if offer.get(
            "Statut") in STATUSES else []  # one background per row: new offers first, then the status
        if offer.get("En ligne") == EXPIRED:
            tags.append("expired")
        shown = [value(offer.get(column, "")) if column in TRANSLATED_COLUMNS else offer.get(column, "")
                 for column in TABLE_COLUMNS]
        if offer.get("Republiée"):  # published again after it was gone
            shown[list(TABLE_COLUMNS).index("Titre")] = "↻ " + str(shown[list(TABLE_COLUMNS).index("Titre")])
        for column in BADGE_COLUMNS:  # shown by their badge, over the cell
            shown[list(TABLE_COLUMNS).index(column)] = ""
        return {"tags": tags, "image": self._marker(offer), "values": shown}

    def _badge(self, iid: str, column: str) -> tuple[str, str, str] | None:
        """(text, background, foreground) of the badge of an offer in a column; None for an empty cell."""
        offer = self.offers[int(iid)]
        dark = self.theme == "dark"
        if column == "Score":
            level = score_level(offer.get("Score", ""), self.best_score)
            return (str(offer["Score"]), *SCORE_COLORS[level][dark]) if level else None
        text = offer.get(column, "")
        colors = badge_colors(column, text, dark)
        return (value(text), *colors) if colors else None

    def _update_rows(self, indexes: list[int]) -> None:
        """After a status or note change: only these rows are drawn again, the 300 others stay.
        When the change moves offers in or out of the list or in its order (a filter or a sort on what changed),
        the whole list is drawn again."""
        self.offers_version += 1
        keep = self.table.selection()
        if [str(index) for index in self._visible_offers()] != list(self.table.get_children()):
            self._show_offers()
            self.table.selection_set([iid for iid in keep if self.table.exists(iid)])
            return
        for index in indexes:
            if self.table.exists(str(index)):
                self.table.item(str(index), **self._row(self.offers[index]))
        self.badges.refresh()
        self._show_details()

    def _show_offers(self) -> None:
        self.table.delete(*self.table.get_children())
        visible = self._visible_offers()
        for index in visible:
            self.table.insert("", "end", iid=str(index), **self._row(self.offers[index]))
        new = sum(1 for offer in self.offers if offer.get("_new"))
        self.count_label.configure(text=_("{shown} / {total} offres").format(shown=len(visible), total=len(self.offers))
                                   + (" · " + _("{count} nouvelles").format(count=new) if new else ""))
        self.top_count.configure(text=offer_count(len(visible), len(self.offers)))
        self.badges.refresh()
        self._show_details()
        self._show_chips()
        self._show_empty(len(visible))

    def _active_filters(self) -> list[tuple[str, str, object]]:
        """The filters on: (key for _visible_offers' skip, its name shown, what takes it away)."""
        filters = []
        if self.filter_category.get() != _(ALL):
            filters.append(("category", f"{_('Catégorie')} : {self.filter_category.get()}",
                            lambda: self.filter_category.set(_(ALL))))
        if self.filter_status.get() != _(ALL):
            filters.append(("status", f"{_('Statut')} : {self.filter_status.get()}",
                            lambda: self.filter_status.set(_(ALL))))
        if self.filter_text.get().strip():
            filters.append(("text", f"« {self.filter_text.get().strip()} »", lambda: self.filter_text.set("")))
        for column, label, _width in FILTERED_COLUMNS:
            variable = self.column_filters[column][0]
            if variable.get() != _(ALL):
                filters.append((column, f"{_(label)} : {variable.get()}", lambda v=variable: v.set(_(ALL))))
        if self.only_new.get():
            filters.append(("new", _("Nouvelles seulement"), lambda: (self.only_new.set(False), self._show_offers())))
        return filters

    def _show_chips(self) -> None:
        """One label per filter on ("Site : Djinni  ✕"): a click on it takes that filter away."""
        for child in self.chips.winfo_children():
            child.destroy()
        chips = [(text, clear) for _key, text, clear in self._active_filters()]
        if not self.hide_expired.get():
            chips.append((_("Expirées affichées"), lambda: (self.hide_expired.set(True), self._show_offers())))
        if not chips:
            self.chips.pack_forget()
            return
        for text, clear in chips:  # cleared once the click is over: the label goes away with the redraw
            ttk.Button(self.chips, text=f"{text}  ✕", style="Chip.TButton",
                       command=lambda c=clear: self.root.after_idle(c)).pack(side="left", padx=(0, 6))
        self.chips.pack(fill="x", pady=(0, 6), before=self.results_panes)

    def _show_empty(self, shown: int) -> None:
        """Over an empty table, a message: no offer yet (go and search), or what hides them all and the filter
        to take away to see the most."""
        if shown or not self.ready or self.loaded != self.loads:
            self.empty_panel.place_forget()
            return
        for child in self.empty_buttons.winfo_children():
            child.destroy()
        buttons = []
        if not self.offers:
            title = _("Aucune offre pour l'instant")
            text = _("Lance une recherche : les offres qui te correspondent s'afficheront ici, et dans "
                     "results/jobs.xlsx.")
            buttons.append((_("Aller à l'onglet Recherche"), lambda: self.notebook.select(self.search_tab), True))
        else:
            filters = self._active_filters()
            hidden_expired = sum(1 for offer in self.offers if offer.get("En ligne") == EXPIRED)
            title = _("Aucune offre avec ces filtres")
            if not filters and self.hide_expired.get() and hidden_expired:
                text = _("Tes {count} offres sont expirées, et les expirées sont masquées.").format(count=hidden_expired)
                buttons.append((_("Afficher les expirées"),
                                lambda: (self.hide_expired.set(False), self._show_offers()), True))
            else:
                text = _("Les {count} offres sont cachées par les filtres.").format(count=len(self.offers))
                # the filter that, taken away alone, shows the most offers
                counts = [(len(self._visible_offers(skip=key)), name, clear) for key, name, clear in filters]
                best = max(counts, key=lambda item: item[0], default=None)
                if best and best[0]:
                    text += " " + _("Sans « {filter} », il y en aurait {count}.").format(filter=best[1], count=best[0])
                    buttons.append((_("Retirer « {filter} »").format(filter=best[1]), best[2], True))
                if self.filter_text.get().strip() and not self.search_descriptions.get():
                    buttons.append((_("Chercher aussi dans les descriptions"),
                                    lambda: (self.search_descriptions.set(True), self._show_offers()), False))
                buttons.append((_("Tout afficher"), self._clear_filters, False))
        self.empty_title.configure(text=title)
        self.empty_text.configure(text=text)
        for label, command, main in buttons:  # done once the click is over: the panel may go away with it
            ttk.Button(self.empty_buttons, text=label, style="Accent.TButton" if main else "TButton",
                       command=lambda c=command: self.root.after_idle(c)).pack(side="left", padx=4)
        self.empty_panel.place(relx=0.5, rely=0.45, anchor="center")
        self.empty_panel.lift()

    def _clear_filters(self) -> None:
        for variable in (self.filter_category, self.filter_status,
                         *(variable for variable, _box in self.column_filters.values())):
            variable.set(_(ALL))
        self.filter_text.set("")
        self.only_new.set(False)
        self._show_offers()

    def show_in_results(self, column: str, shown: str) -> None:
        """A click in Statistics: the Results tab with only those offers. column is Catégorie, Statut, Site,
        Mode de travail or Contrat (their filter), or "" to search for the words (a city, a company)."""
        self._clear_filters()
        if shown == value("non précisé"):
            shown = _(NOT_STATED)
        if column == "Catégorie":
            self.filter_category.set(shown)
        elif column == "Statut":
            self.filter_status.set(shown)
        elif column in self.column_filters:
            self.column_filters[column][0].set(shown)
        else:
            self.filter_text.set(shown)
        self.notebook.select(self.results_tab)

    def _go_to_search(self) -> str:
        self.notebook.select(self.results_tab)
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")
        return "break"

    # ---- filters kept and views (window/memory.py) ----

    def filters_state(self) -> dict:
        """The filters of the table by their French names, so they still apply in another language."""
        def french(shown: str) -> str:
            marks = {_(ALL): "*all", _(NO_STATUS): "*none", _(NOT_STATED): "*unstated"}
            return marks.get(shown) or to_french(shown)
        return {"category": french(self.filter_category.get()), "status": french(self.filter_status.get()),
                "text": self.filter_text.get(), "descriptions": self.search_descriptions.get(),
                "only_new": self.only_new.get(), "hide_expired": self.hide_expired.get(),
                "columns": {column: french(variable.get()) for column, (variable, _box) in self.column_filters.items()}}

    def apply_filters_state(self, state: dict, sort=None) -> None:
        """Puts back filters (and a sort) saved by filters_state, then shows the table once."""
        def shown(french: str) -> str:
            marks = {"*all": _(ALL), "*none": _(NO_STATUS), "*unstated": _(NOT_STATED)}
            return marks.get(french) or value(french)
        self.quiet_filters = True
        try:
            self.filter_category.set(shown(state.get("category", "*all")))
            self.filter_status.set(shown(state.get("status", "*all")))
            self.filter_text.set(state.get("text", ""))
            self.search_descriptions.set(bool(state.get("descriptions", True)))
            self.only_new.set(bool(state.get("only_new", False)))
            self.hide_expired.set(bool(state.get("hide_expired", True)))
            for column, (variable, _box) in self.column_filters.items():
                variable.set(shown(state.get("columns", {}).get(column, "*all")))
            if sort and len(sort) == 2:
                self.sort = (str(sort[0]), bool(sort[1]))
        finally:
            self.quiet_filters = False
        self._show_offers()

    def _views_menu(self, parent) -> tk.Menu:
        """The Views menu, filled again each time it opens: the views saved, then save or delete one."""
        menu = tk.Menu(parent, tearoff=False)

        def fill() -> None:
            menu.delete(0, "end")
            saved = memory.views()
            for view in saved:
                menu.add_command(label=view["name"], command=lambda v=view: self._apply_view(v))
            if not saved:
                menu.add_command(label=_("Pas encore de vue enregistrée"), state="disabled")
            menu.add_separator()
            menu.add_command(label=_("Enregistrer les filtres actuels comme vue…"), command=self._save_view)
            if saved:
                delete = tk.Menu(menu, tearoff=False)
                for view in saved:
                    delete.add_command(label=view["name"], command=lambda n=view["name"]: self._delete_view(n))
                menu.add_cascade(label=_("Supprimer une vue"), menu=delete)
        menu.configure(postcommand=fill)
        return menu

    def _apply_view(self, view: dict) -> None:
        self.apply_filters_state(view.get("filters", {}), view.get("sort"))
        self.toast(_("Vue « {name} » appliquée.").format(name=view["name"]))

    def _save_view(self) -> None:
        name = simpledialog.askstring(TITLE, _("Nom de la vue (par exemple « Data à Limassol ») :"),
                                      parent=self.root)
        if name and name.strip():
            memory.save_view(name.strip(), self.filters_state(), list(self.sort))
            self.toast(_("Vue « {name} » enregistrée : elle est dans le menu Vues.").format(name=name.strip()))

    def _delete_view(self, name: str) -> None:
        if messagebox.askyesno(TITLE, _("Supprimer la vue « {name} » ?").format(name=name)):
            memory.delete_view(name)
            self.toast(_("Vue « {name} » supprimée.").format(name=name))

    def _sort_by(self, column: str) -> None:
        current, descending = self.sort
        self.sort = (column, not descending if current == column else column == "Score")
        self._show_offers()

    def _selected(self) -> list[dict]:
        return [self.offers[int(iid)] for iid in self.table.selection()]

    def _show_details(self) -> None:
        """The offer sheet: title (a click opens the offer), company and city, badges, salary compared with its
        category, dates; then the description in paragraphs, the skills found and the words searched lit."""
        selected = self._selected()
        description, skills = "", []
        for child in self.sheet_badges.winfo_children():
            child.destroy()
        self.sheet_badges.configure(background=getattr(self, "background", "#fafafa"))  # before the theme too
        if len(selected) == 1:
            offer = selected[0]
            self.sheet_title.configure(text=offer.get("Titre", ""))
            self.sheet_place.configure(text="   ·   ".join(
                part for part in (offer.get("Entreprise"), offer.get("Ville"), offer.get("Site")) if part))
            self._badges(offer)
            self._us_line(offer)
            self.sheet_salary.configure(text=salary_comparison(offer, self.offers))
            online = {"oui": _("oui"), EXPIRED: _("non, expirée")}.get(offer.get("En ligne", ""), _("pas encore vérifié"))
            self.sheet_dates.configure(text="   ·   ".join([
                _("Compétences trouvées : {skills}").format(skills=offer.get("Compétences") or _("aucune de ta liste")),
                _("Publiée : {date}").format(date=offer.get("Publiée") or _("non précisé")),
                _("Trouvée le {date}").format(date=offer.get("Trouvée le", "")),
                _("En ligne : {state}").format(state=online)
                + (" " + _("(vérifiée le {date})").format(date=offer["Vérifiée le"]) if offer.get("Vérifiée le") else ""),
                *([_("Statut modifié le {date}").format(date=offer["Statut modifié le"])]
                  if offer.get("Statut modifié le") else [])]))
            self.notes.set(offer.get("Notes", ""))
            description = offer.get("Description") or self.descriptions.get(offer.get("Lien", ""), "")
            if description:
                description = format_description(description)
                skills = [name.strip() for name in offer.get("Compétences", "").split(",") if name.strip()]
            else:
                description = _("Pas de description enregistrée pour cette offre : clique sur « Charger la description ».")
        else:
            self.notes.set("")
            self.sheet_title.configure(text=_("{count} offres sélectionnées").format(count=len(selected)) if selected
                                       else _("Double-clique sur une offre pour l'ouvrir. Clique sur un titre de colonne "
                                              "pour trier."))
            for label in (self.sheet_place, self.sheet_salary, self.sheet_dates):
                label.configure(text="")
            self.sheet_us.pack_forget()
        self.description.configure(state="normal")
        self.description.delete("1.0", "end")
        self.description.insert("1.0", description)
        for line in heading_lines(description):  # the parts of the description in bold
            self.description.tag_add("heading", f"{line}.0", f"{line}.end")
        for skill in skills:  # the skills of your list it asks for
            start = "1.0"
            while True:
                start = self.description.search(rf"\m{re.escape(skill)}\M", start, stopindex="end", nocase=True,
                                                regexp=True)
                if not start:
                    break
                end = f"{start}+{len(skill)}c"
                self.description.tag_add("skill", start, end)
                start = end
        self._highlight_search()
        self.description.configure(state="disabled")

    def _badges(self, offer: dict) -> None:
        """The small coloured labels of the sheet: Score, status, new or republished, category, work mode..."""
        colors = BADGES.get(self.theme, BADGES["light"])
        badges = [(f"Score {offer.get('Score') or 0}", "plain")]
        if offer.get("Statut") in STATUS_COLORS:
            badges.append((value(offer["Statut"]), offer["Statut"]))
        if offer.get("_new"):
            badges.append((_("Nouvelle"), "new"))
        if offer.get("Republiée"):
            badges.append((_("Republiée (déjà vue le {date})").format(date=offer["Republiée"]), "republished"))
        if offer.get("En ligne") == EXPIRED:
            badges.append((_("Expirée"), "expired"))
        unstated = {"", "non précisé", "page non lue"}
        if offer.get("Zone"):
            badges.append((value(offer["Zone"]), "zone"))
        for column in ("Catégorie", "Mode de travail", "Contrat", "Expérience"):
            if offer.get(column, "") not in unstated:
                badges.append((value(offer[column]), "plain"))
        for text, kind in badges:
            background, ink = ((STATUS_COLORS[kind], "#ffffff") if kind in STATUS_COLORS else colors[kind])
            tk.Label(self.sheet_badges, text=text, background=background, foreground=ink, font="RJText",
                     padx=8, pady=1).pack(side="left", padx=(0, 6))

    def _us_line(self, offer: dict) -> None:
        """What the posting says that matters for working for the USA: "⚠ US citizenship required · New York hours
        (7 h of difference)". Hidden when it says nothing about it."""
        description = offer.get("Description") or self.descriptions.get(offer.get("Lien", ""), "")
        parts = [_(warning) for warning in zones.location_warnings(description)]
        hours = zones.us_hours(description)
        if hours:
            city, gap = hours
            parts.append(_("Horaires de {city} ({gap} h de décalage avec Chypre)").format(city=_(city), gap=gap) if city
                         else _("Horaires américains ({gap} h de décalage avec Chypre)").format(gap=gap))
        if not parts:
            self.sheet_us.pack_forget()
            return
        red, amber = US_LINE.get(self.theme, US_LINE["light"])
        self.sheet_us.configure(text="⚠ " + "  ·  ".join(parts), foreground=red if len(parts) > bool(hours) else amber)
        self.sheet_us.pack(anchor="w", fill="x", before=self.sheet_salary)

    def _status_menu(self, parent) -> tk.Menu:
        menu = tk.Menu(parent, tearoff=False)
        for number, status in enumerate(STATUSES, start=1):  # the key that does the same, on the table
            menu.add_command(label=value(status), accelerator=str(number), command=lambda s=status: self.set_status(s))
        menu.add_separator()
        menu.add_command(label=_("Effacer le statut"), accelerator="0", command=lambda: self.set_status(""))
        return menu

    def _offer_menu(self, event) -> None:
        """Right-click on an offer: what you can do with it, without going to the buttons."""
        row = self.table.identify_row(event.y)
        if not row:
            return
        if row not in self.table.selection():
            self.table.selection_set(row)
        menu = tk.Menu(self.table, tearoff=False)
        menu.add_command(label=_("Ouvrir l'offre"), command=self.open_offers)
        menu.add_cascade(label=_("Statut"), menu=self._status_menu(menu))
        menu.add_command(label=_("Copier le lien"), command=self.copy_links)
        menu.add_separator()
        menu.add_command(label=_("Annuler"), accelerator=f"{MENU_KEY}Z", command=self.undo)
        menu.add_command(label=_("Actualiser les résultats"), accelerator="F5", command=self.load_offers)
        menu.tk_popup(event.x_root, event.y_root)

    def copy_links(self) -> None:
        links = [offer["Lien"] for offer in self._selected() if offer.get("Lien")]
        if links:
            self.root.clipboard_clear()
            self.root.clipboard_append("\n".join(links))
            self.toast(_("{count} lien(s) copié(s).").format(count=len(links)))

    def _highlight_search(self) -> None:
        """Marks the searched words in the description shown, with or without their accents."""
        length = tk.IntVar()
        for phrase in parse_search(self.filter_text.get())[0]:
            start = "1.0"
            while len(phrase) > 1:
                start = self.description.search(search_pattern(phrase), start, stopindex="end", nocase=True,
                                                regexp=True, count=length)
                if not start or not length.get():
                    break
                end = f"{start}+{length.get()}c"
                self.description.tag_add("match", start, end)
                start = end

    def _lower_description(self, offer: dict) -> str:
        link = offer.get("Lien", "")
        if link not in self.lower_descriptions:
            self.lower_descriptions[link] = fold(offer.get("Description") or self.descriptions.get(link, ""))
        return self.lower_descriptions[link]

    def _marker(self, offer: dict) -> tk.PhotoImage:
        key = (self.category_colors.get(offer.get("Catégorie", "")), STATUS_COLORS.get(offer.get("Statut", "")))
        if key not in self.markers:
            self.markers[key] = marker(*key)
        return self.markers[key]

    def open_offers(self) -> None:
        for offer in self._selected()[:10]:
            if offer.get("Lien"):
                webbrowser.open(offer["Lien"])

    def _can_write(self) -> bool:
        """False, with the reason shown, when the offers can't be changed now."""
        if self.process:
            messagebox.showinfo(TITLE, _("Attends la fin de la recherche pour modifier une offre."))
            return False
        import results_file
        if results_file.is_locked():
            messagebox.showerror(TITLE, _("jobs.xlsx est ouvert dans Excel : ferme-le, puis recommence."))
            return False
        return True

    def _write_field(self, header: str, text: str) -> bool:
        """Changes Statut or Notes of the selected offers: in the table at once, in jobs.xlsx in the background."""
        selected = self._selected()
        if not selected:
            messagebox.showinfo(TITLE, _("Sélectionne d'abord une ou plusieurs offres dans la liste."))
            return False
        if not self._can_write():
            return False
        import results_file
        before = {offer["Lien"]: (offer.get(header, ""), offer.get("Statut modifié le", "")) for offer in selected}
        links = list(before)
        for offer in selected:
            offer[header] = text
            if header == "Statut":
                offer["Statut modifié le"] = time.strftime("%Y-%m-%d") if text else ""
        self.undo_steps = (self.undo_steps + [(header, before)])[-UNDO_STEPS:]
        self.files.add(lambda: results_file.set_field(links, header, text), failed=self._not_saved)
        self._read_again_if_reading()
        return True

    def _read_again_if_reading(self) -> None:
        """A reading of jobs.xlsx asked before this change would show the file without it: read it again after."""
        if self.loaded != self.loads:
            self.load_offers()

    def _not_saved(self, error: Exception) -> None:
        """A change could not reach jobs.xlsx: say so, and show the file as it really is."""
        self.undo_steps.clear()  # they may no longer match the file
        self.load_offers()
        if self.error_shown:  # one message for several changes that failed together
            return
        self.error_shown = True
        try:
            messagebox.showerror(TITLE, _("jobs.xlsx est ouvert dans Excel : ferme-le, puis recommence.")
                                 if isinstance(error, PermissionError) else
                                 _("Le changement n'a pas pu être enregistré dans jobs.xlsx ({error}).").format(
                                     error=error))
        finally:
            self.error_shown = False

    def _undo_key(self, event) -> str | None:
        """Ctrl+Z: in a text field it stays the field's own; elsewhere it takes back the last status or note."""
        if isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Text)):
            return None
        self.undo()
        return "break"

    def undo(self) -> None:
        """Puts back the status or note the last change replaced, in the file and in the table."""
        if not self.undo_steps:
            self.toast(_("Rien à annuler."))
            return
        if not self._can_write():
            return
        import results_file
        header, before = self.undo_steps.pop()
        groups: dict[tuple[str, str], list[str]] = {}
        for link, old in before.items():
            groups.setdefault(old, []).append(link)

        def write() -> None:
            for (old_value, old_date), links in groups.items():
                results_file.set_field(links, header, old_value)
                if header == "Statut":  # set_field dated the change: give back the earlier date
                    results_file.set_field(links, "Statut modifié le", old_date)
        self.files.add(write, failed=self._not_saved)
        self._read_again_if_reading()
        for offer in self.offers:
            if offer.get("Lien") in before:
                old_value, old_date = before[offer["Lien"]]
                offer[header] = old_value
                if header == "Statut":
                    offer["Statut modifié le"] = old_date
        self._update_rows([index for index, offer in enumerate(self.offers) if offer.get("Lien") in before])
        what = _("statut") if header == "Statut" else _("note")
        self.toast(_("Annulé : {what} de {count} offre(s).").format(what=what, count=len(before)))

    def set_status(self, status: str) -> None:
        if self._write_field("Statut", status):
            rows = [int(iid) for iid in self.table.selection()]
            self._update_rows(rows)
            self.toast(_("Statut « {status} » : {count} offre(s).").format(status=value(status), count=len(rows))
                       if status else _("Statut effacé : {count} offre(s).").format(count=len(rows)))

    def save_notes(self) -> None:
        if self._write_field("Notes", self.notes.get().strip()):
            self._update_rows([int(iid) for iid in self.table.selection()])
            self.toast(_("Note enregistrée."))

    def load_description(self) -> None:
        """Reads the description of the selected offer from its page, and keeps it for next time."""
        selected = self._selected()
        if len(selected) != 1 or not self.ready:
            return
        link = selected[0].get("Lien", "")
        self.load_button.configure(state="disabled")

        def read() -> None:
            import results_file
            from sources.common import is_click_link, new_session, opened_by_person_only, page_text
            try:
                if opened_by_person_only(link) and not is_click_link(link):  # a person opening a paid click is fine
                    raise RuntimeError(_("ce site interdit aux programmes de lire ses pages, ouvre l'offre dans le "
                                         "navigateur"))
                text, ok = page_text(new_session(), link), True
            except Exception as exc:
                text, ok = _("La page de l'offre n'a pas pu être lue ({error}).").format(error=exc), False
            else:
                def keep() -> None:
                    if self.process:  # the search is writing the same files: the text stays in the window only
                        return
                    results_file.save_descriptions({link: text})
                    try:  # also in the Description column of jobs.xlsx, when Excel doesn't hold it
                        results_file.set_field([link], "Description", text)
                    except PermissionError:
                        pass
                self.files.add(keep)

            def done() -> None:
                if ok:
                    self.descriptions[link] = text
                    self.lower_descriptions.pop(link, None)
                self.load_button.configure(state="normal")
                self._show_details()
                if link not in self.descriptions:
                    self.description.configure(state="normal")
                    self.description.delete("1.0", "end")
                    self.description.insert("1.0", text)
                    self.description.configure(state="disabled")
            self.messages.put(("call", done))
        threading.Thread(target=read, daemon=True).start()

    def open_results(self) -> None:
        if EXCEL_FILE.exists():
            desktop.open_file(EXCEL_FILE)
        else:
            messagebox.showinfo(TITLE, _("Pas encore de résultats : lance d'abord une recherche."))

    def _show_stats(self) -> None:
        """Draws Statistics when it is the tab shown; it is built the first time it is opened, and drawn again
        only when the offers or the look changed since (going back and forth between tabs redraws nothing)."""
        if self.built and not self.rebuilding and self.notebook.select() == str(self.stats_tab):
            if self.stats is None:
                self.stats = StatsView(self.stats_tab, pick=self.show_in_results)
                self.stats_drawn = None
            drawn = (self.offers_version, self.theme, self.background)
            if drawn != self.stats_drawn:
                self.stats.show(self.offers, self.theme, self.background)
                self.stats_drawn = drawn
