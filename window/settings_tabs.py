"""The settings tabs: job types, experience and cities, more filters, sites."""
import tkinter as tk
from tkinter import messagebox, ttk

import settings as app_settings
from i18n import _, value
from window import site_health
from window.common import HISTORY_FILE, TITLE, Tooltip, join_list, split_list
from window.info_tab import ANDORRA_HEADING, EUROPE_HEADING, USA_HEADING
from zones import REMOTE_COUNTRIES


class SettingsTabs:
    """The settings tabs, and the settings between the form and settings.json.

    Part of App (app.py), so it shares its attributes.
    """

    def _make_settings_variables(self) -> None:
        """The values of the settings tabs. They exist from the start, the tabs' widgets only once opened."""
        self.max_years, self.max_age, self.keep_days, self.max_pages = (tk.IntVar() for _i in range(4))
        self.seniority, self.languages, self.cities, self.places, self.exclude, self.remote = (
            tk.StringVar() for _i in range(6))
        self.required, self.forbidden, self.companies_out, self.skills = (tk.StringVar() for _i in range(4))
        self.min_salary = tk.IntVar()
        self.contract_vars = {name: tk.BooleanVar() for name in app_settings.CONTRACTS}
        self.mode_vars = {name: tk.BooleanVar() for name in app_settings.WORK_MODES}
        self.site_vars = {name: tk.BooleanVar() for name in app_settings.SITE_NAMES}
        self.site_health_labels: dict[str, tuple[ttk.Label, Tooltip]] = {}  # once the Sites tab is open
        self.health_summary: dict[str, ttk.Label] = {}
        self.site_checks: dict[str, ttk.Checkbutton] = {}  # to go to a site named in the summary
        self.health_records: dict[str, dict] = {}
        self.health_groups: dict[str, list[str]] = {}
        self.us_remote = tk.BooleanVar()
        self.country_vars = {code: tk.BooleanVar() for code in REMOTE_COUNTRIES}  # France, UK, Andorra
        self.careerfinders_vars = {name: tk.BooleanVar() for name in app_settings.CAREERFINDERS_CATEGORIES}
        self.type_data: list[dict] = []  # the job types while their tab hasn't been opened
        self.type_rows: list[dict] = []  # their widgets, once it has
        self.types_built = False

    def _fields(self, tab: ttk.Frame, fields: list[tuple[str, tk.Widget, str]], start: int = 0) -> int:
        """Label, field and hint, one under the other; returns the next free row."""
        tab.columnconfigure(1, weight=1)
        for row, (label, widget, hint) in enumerate(fields, start=start):
            ttk.Label(tab, text=label).grid(row=2 * row, column=0, sticky="w", padx=(0, 12), pady=(8, 0))
            widget.grid(row=2 * row, column=1, sticky="w" if isinstance(widget, (ttk.Spinbox, ttk.Frame)) else "ew",
                        pady=(8, 0))
            ttk.Label(tab, text=hint, style="Hint.TLabel", wraplength=720).grid(row=2 * row + 1, column=1, sticky="w")
        return start + len(fields)

    def _build_filters(self, tab: ttk.Frame) -> None:
        self._fields(tab, [
            (_("Expérience maximum (années)"), ttk.Spinbox(tab, from_=0, to=15, width=6, textvariable=self.max_years),
             _("Chaque nouvelle offre est lue : si elle demande plus d'années, elle est écartée. "
               "Les titres « junior », « graduate », « trainee »… sont toujours gardés.")),
            (_("Exclure les titres de niveau"), ttk.Entry(tab, textvariable=self.seniority),
             _("Mots séparés par des virgules (senior, lead, director…).")),
            (_("Écarter les offres qui exigent"), ttk.Entry(tab, textvariable=self.languages),
             _("Langues, en anglais, séparées par des virgules (greek, russian…). Une offre est écartée si "
               "elle est écrite dans cette langue ou la demande. « Greek is a plus » ne l'écarte pas.")),
            (_("Villes"), ttk.Entry(tab, textvariable=self.cities),
             _("Avec leurs autres orthographes et leurs quartiers. Les offres qui indiquent seulement « Cyprus » "
               "sont gardées.")),
            (_("Lieux exclus"), ttk.Entry(tab, textvariable=self.places),
             _("Une offre qui cite aussi un de ces lieux est en fait à l'étranger (« Limassol, Dubai »).")),
            (_("Offres publiées depuis moins de (jours)"),
             ttk.Spinbox(tab, from_=1, to=365, width=6, textvariable=self.max_age),
             _("31 = un mois. Ergodotisi ne donne pas la date : ses offres sont toujours gardées.")),
            (_("Retirer du fichier les offres trouvées il y a plus de (jours)"),
             ttk.Spinbox(tab, from_=0, to=365, width=6, textvariable=self.keep_days),
             _("À chaque recherche. Les offres qui ont un Statut restent. 0 = ne jamais retirer.")),
            (_("Autres mots exclus du titre"), ttk.Entry(tab, textvariable=self.exclude),
             _("Par exemple les langues que tu ne parles pas (« Russian speaking sales »…).")),
            (_("Télétravail : zones acceptées"), ttk.Entry(tab, textvariable=self.remote),
             _("Pour les sites de télétravail et Djinni. Beaucoup d'offres sont réservées aux États-Unis.")),
            (_("Pages lues par site et par recherche"), ttk.Spinbox(tab, from_=1, to=10, width=6,
                                                                    textvariable=self.max_pages),
             _("Plus de pages = plus d'offres, mais une recherche plus longue.")),
        ])

    def _build_more_filters(self, tab: ttk.Frame) -> None:
        contracts, modes = ttk.Frame(tab), ttk.Frame(tab)
        for box, variables in ((contracts, self.contract_vars), (modes, self.mode_vars)):
            for name, variable in variables.items():
                ttk.Checkbutton(box, text=value(name), variable=variable).pack(side="left", padx=(0, 14))
        self._fields(tab, [
            (_("Compétences (Score)"), ttk.Entry(tab, textvariable=self.skills),
             _("Chaque compétence trouvée dans l'offre ajoute des points à son Score : 1, ou le poids écrit "
               "après deux-points (python:3, sql:2). Trie par Score pour voir d'abord les offres qui te "
               "correspondent le mieux.")),
            (_("Mots obligatoires dans l'offre"), ttk.Entry(tab, textvariable=self.required),
             _("L'offre doit contenir au moins un de ces mots (par exemple sql, python). Vide = pas de condition.")),
            (_("Mots interdits dans l'offre"), ttk.Entry(tab, textvariable=self.forbidden),
             _("L'offre est écartée si elle contient un de ces mots (« commission only », « night shift »…).")),
            (_("Entreprises exclues"), ttk.Entry(tab, textvariable=self.companies_out),
             _("Les offres de ces entreprises sont ignorées.")),
            (_("Contrats acceptés"), contracts,
             _("Une offre qui ne précise pas son contrat est toujours gardée.")),
            (_("Modes de travail acceptés"), modes,
             _("Une offre qui ne précise pas où l'on travaille est toujours gardée.")),
            (_("Salaire minimum (€ brut par mois)"),
             ttk.Spinbox(tab, from_=0, to=20000, increment=100, width=8, textvariable=self.min_salary),
             _("Les salaires annuels sont divisés par 12. Une offre sans salaire indiqué est gardée. "
               "0 = pas de condition.")),
        ])

    def _build_sites(self, tab: ttk.Frame) -> None:
        # the tab may be built again (theme, text size)
        self.site_health_labels, self.health_summary, self.site_checks = {}, {}, {}
        self.sites_wrap_width = 0  # the width of the columns when their texts were last wrapped
        self.sites_inner = tab
        top = self.health_top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, 4))
        ttk.Label(top, text=_("Sites à interroger :"), font="RJSection").pack(side="left")
        # the health of the sites at the last search: how many are fine, to fix, blocked, down (details under each
        # site); a click on a count lists its sites
        for key in ("down", "blocked", "fix", "ok"):
            label = self.health_summary[key] = ttk.Label(top, cursor="hand2")
            label.pack(side="right", padx=(12, 0))
            label.bind("<Button-1>", lambda event, k=key: self.health_menu(k, event.widget))
            Tooltip(label, _("Clique pour voir ces sites."))
        ttk.Label(top, text=_("À la dernière recherche :"), style="Hint.TLabel").pack(side="right")
        # under it, the sites that can't be read any more, by name (filled in by refresh_site_health)
        self.health_names = ttk.Frame(tab)
        columns = ttk.Frame(tab)
        columns.pack(anchor="w", fill="x")
        all_hints: list[ttk.Label] = []
        for column, (group, names) in enumerate(app_settings.SITE_GROUPS.items()):
            columns.columnconfigure(column, weight=1, uniform="sites")
            sites = ttk.LabelFrame(columns, text=_(group), padding=8)
            sites.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
            hints = []
            for name in names:
                # "Djinni (tech : Chypre et télétravail…)": the name ticked, what it holds written under it
                site, _sep, about = _(app_settings.SITE_NAMES[name]).partition(" (")
                check = self.site_checks[name] = ttk.Checkbutton(sites, text=site, variable=self.site_vars[name],
                                                                 style="Site.TCheckbutton")
                check.pack(anchor="w", pady=(4, 0))
                if about:
                    hints.append(ttk.Label(sites, text=about.removesuffix(")"), style="Hint.TLabel", wraplength=170))
                    hints[-1].pack(anchor="w", padx=(22, 0))
                health = ttk.Label(sites, style="Hint.TLabel", wraplength=170)  # "● 12 offres lues · hier"
                health.pack(anchor="w", padx=(22, 0))
                hints.append(health)
                self.site_health_labels[name] = (health, Tooltip(health))
            if group == "Télétravail":
                ttk.Separator(sites).pack(fill="x", pady=(10, 6))
                for code, text in (("france", _("Télétravail réservé à la France")),
                                   ("uk", _("Télétravail réservé au Royaume-Uni"))):
                    ttk.Checkbutton(sites, text=text, variable=self.country_vars[code],
                                    style="Site.TCheckbutton").pack(anchor="w", pady=(4, 0))
                hints.append(ttk.Label(sites, style="Hint.TLabel", wraplength=170, text=_(
                    "Gardé aussi sur ces sites et pour les entreprises suivies : « UK Only », « Remote - France ». "
                    "Il faut souvent y vivre, ou y avoir le droit de travailler.")))
                hints[-1].pack(anchor="w", padx=(22, 0))
                link = ttk.Label(sites, text=_("Ce qu'il faut pour la France et le Royaume-Uni →"), cursor="hand2",
                                 foreground="#4a90e8" if self.theme == "dark" else "#1f6fd1", wraplength=170)
                link.pack(anchor="w", pady=(8, 0))
                link.bind("<Button-1>", lambda event: self.show_info(EUROPE_HEADING))
                hints.append(link)
            if group == "Andorre":
                ttk.Separator(sites).pack(fill="x", pady=(10, 6))
                ttk.Checkbutton(sites, text=_("Télétravail réservé à l'Andorre"), variable=self.country_vars["andorra"],
                                style="Site.TCheckbutton").pack(anchor="w")
                hints.append(ttk.Label(sites, style="Hint.TLabel", wraplength=170, text=_(
                    "Gardé aussi sur Himalayas, Jobgether et les sites de télétravail : « Remote - Andorra ». Il faut "
                    "un permis de travail pour vivre en Andorre.")))
                hints[-1].pack(anchor="w", padx=(22, 0))
                link = ttk.Label(sites, text=_("Ce qu'il faut pour travailler en Andorre →"), cursor="hand2",
                                 foreground="#4a90e8" if self.theme == "dark" else "#1f6fd1", wraplength=170)
                link.pack(anchor="w", pady=(8, 0))
                link.bind("<Button-1>", lambda event: self.show_info(ANDORRA_HEADING))
                hints.append(link)
            if group == "États-Unis":
                ttk.Separator(sites).pack(fill="x", pady=(10, 6))
                ttk.Checkbutton(sites, text=_("Télétravail réservé aux USA"), variable=self.us_remote,
                                style="Site.TCheckbutton").pack(anchor="w")
                hints.append(ttk.Label(sites, style="Hint.TLabel", wraplength=170, text=_(
                    "Gardé aussi sur les sites de télétravail (RemoteOK, Remotive…). Ces offres demandent "
                    "presque toujours le droit de travailler aux États-Unis.")))
                hints[-1].pack(anchor="w", padx=(22, 0))
                link = ttk.Label(sites, text=_("Ce qu'il faut pour travailler aux États-Unis →"), cursor="hand2",
                                 foreground="#4a90e8" if self.theme == "dark" else "#1f6fd1", wraplength=170)
                link.pack(anchor="w", pady=(8, 0))
                link.bind("<Button-1>", lambda event: self.show_info(USA_HEADING))
                hints.append(link)
            all_hints += hints
        # names and hints wrap to the width of a column, whatever the size of the window and of the text
        columns.bind("<Configure>", lambda event: self._wrap_sites(event.width, all_hints,
                                                                   len(app_settings.SITE_GROUPS)))
        self.refresh_site_health()
        box = ttk.LabelFrame(tab, text=_("Catégories lues sur CareerFinders (toutes leurs offres sont prises, "
                                         "puis passent par les mêmes filtres)"), padding=8)
        box.pack(anchor="w", fill="x", pady=(12, 0))
        for index, name in enumerate(app_settings.CAREERFINDERS_CATEGORIES):
            ttk.Checkbutton(box, text=name, variable=self.careerfinders_vars[name]).grid(
                row=index // 4, column=index % 4, sticky="w", padx=(0, 14), pady=1)

    def refresh_site_health(self) -> int:
        """The line under each site, the counts at the top and the tab's title, from the last search
        (.cache/history.json). Returns how many ticked sites can't be read any more: changed, or blocking the app."""
        records = self.health_records = site_health.load(HISTORY_FILE)
        ticked = [name for name, variable in self.site_vars.items() if variable.get()]
        problems = sum(site_health.describe(records.get(name))[0] in site_health.PROBLEMS for name in ticked)
        if getattr(self, "sites_tab_id", None):
            self.notebook.tab(self.sites_tab_id, text=_("Sites") + (f"  ⚠ {problems}" if problems else ""))
        if not self.site_health_labels or not all(label.winfo_exists() for label, _tip in
                                                  self.site_health_labels.values()):
            return problems  # the Sites tab hasn't been opened, or it is being built again
        dark = self.theme == "dark"
        for name, (label, tip) in self.site_health_labels.items():
            verdict, line, tip.text = site_health.describe(records.get(name))
            label.configure(text=f"● {line}", foreground=site_health.COLORS[verdict][dark])
        groups = self.health_groups = site_health.groups(records, list(self.site_health_labels))
        for key, text in (("ok", _("{count} en bon état")), ("fix", _("{count} à corriger")),
                          ("blocked", _("{count} bloqué(s)")), ("down", _("{count} en panne"))):
            shown = groups[key] or key == "ok"
            self.health_summary[key].configure(text=f"● {text.format(count=len(groups[key]))}" if shown else "",
                                               foreground=site_health.COLORS[key][dark])
        self._name_unread_sites(groups, dark)
        return problems

    @staticmethod
    def site_title(name: str) -> str:
        """"Djinni" out of "Djinni (tech : Chypre et télétravail…)"."""
        return _(app_settings.SITE_NAMES[name]).partition(" (")[0]

    def _name_unread_sites(self, groups: dict[str, list[str]], dark: bool) -> None:
        """Under the counts, one line a kind: "● À corriger : CyprusJobs, Jobicy · le code est à adapter".
        A name goes to its site in the tab; past SHOWN names, "et 4 autre(s)" lists them all. Nothing when every
        site was read."""
        shown = 6
        for child in self.health_names.winfo_children():
            child.destroy()
        rows = [(key, title, todo) for key, title, todo in (
            ("fix", _("À corriger :"), _("le site a changé, le code qui le lit est à adapter")),
            ("blocked", _("Bloqués :"), _("ils refusent les programmes : à décocher, rien à corriger")),
            ("down", _("En panne :"), _("sans doute passager, rien à corriger"))) if groups[key]]
        if not rows:
            self.health_names.pack_forget()
            return
        self.health_names.pack(fill="x", pady=(0, 6), after=self.health_top)
        link_color = "#4a90e8" if dark else "#1f6fd1"
        for key, title, todo in rows:
            row = ttk.Frame(self.health_names)
            row.pack(anchor="w", pady=1)
            ttk.Label(row, text=f"● {title}", font="RJBold", foreground=site_health.COLORS[key][dark]).pack(
                side="left")
            names = groups[key]
            for index, name in enumerate(names[:shown]):
                comma = "," if index < min(len(names), shown) - 1 else ""
                link = ttk.Label(row, text=self.site_title(name) + comma, cursor="hand2", foreground=link_color)
                link.pack(side="left", padx=(4 if index == 0 else 2, 0))
                link.bind("<Button-1>", lambda event, n=name: self.go_to_site(n))
                Tooltip(link, site_health.describe(self.health_records.get(name))[2])
            if len(names) > shown:
                more = ttk.Label(row, text=_("et {count} autre(s)").format(count=len(names) - shown), cursor="hand2",
                                 foreground=link_color)
                more.pack(side="left", padx=(4, 0))
                more.bind("<Button-1>", lambda event, k=key: self.health_menu(k, event.widget))
            ttk.Label(row, text=f"· {todo}", style="Hint.TLabel").pack(side="left", padx=(8, 0))

    def health_menu(self, key: str, widget: tk.Widget) -> None:
        """The sites behind a count at the top, in a menu under it: a click on one goes to it in the tab."""
        menu = tk.Menu(widget, tearoff=False)
        names = self.health_groups.get(key, [])
        titles = {"ok": _("Sites en bon état"), "fix": _("Sites à corriger"), "blocked": _("Sites bloqués"),
                  "down": _("Sites en panne")}
        menu.add_command(label=f"{titles[key]} ({len(names)})", state="disabled")
        menu.add_separator()
        for name in names:
            line = site_health.describe(self.health_records.get(name))[1]
            menu.add_command(label=f"{self.site_title(name)}  —  {line}", command=lambda n=name: self.go_to_site(n))
        if not names:
            menu.add_command(label=_("Aucun site"), state="disabled")
        menu.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())

    def go_to_site(self, name: str) -> None:
        """Scrolls the Sites tab to this site if it is out of sight, then makes its line under it flash."""
        check = self.site_checks.get(name)
        if check is None or not check.winfo_exists():
            return
        inner = self.sites_inner
        canvas = inner.master
        self.root.update_idletasks()
        if isinstance(canvas, tk.Canvas) and inner.winfo_height() > 1:
            top = check.winfo_rooty() - inner.winfo_rooty()
            seen_from, seen_to = canvas.canvasy(0), canvas.canvasy(canvas.winfo_height())
            if top < seen_from or top + 80 > seen_to:
                canvas.yview_moveto(max(0, top - 60) / inner.winfo_height())
        check.focus_set()
        label = self.site_health_labels[name][0]
        color = "#6b5900" if self.theme == "dark" else "#fff176"
        for delay, background in ((0, color), (450, ""), (650, color), (1700, "")):
            label.after(delay, lambda b=background: label.winfo_exists() and label.configure(background=b))

    def _wrap_sites(self, width: int, hints: list[ttk.Label], count: int) -> None:
        """Wraps the names and hints of the sites to the width of a column, out of the width of all of them.

        Not out of each column's own width: a text wrapped to it changed the room it asked for, the grid then gave
        its spare pixel to another column, which wrapped its texts again... the window froze (at 1026 px wide).
        The width of all the columns comes from the window only, and a change of height alone changes nothing."""
        if width == self.sites_wrap_width:
            return
        self.sites_wrap_width = width
        column = (width - 8 * (count - 1)) // count - 2  # 8 px between columns; 2 px left for the rounding
        style = ttk.Style()
        # a column, less its border and padding (about 18 px) and the tick before the name (about 22 px)
        if str(style.lookup("Site.TCheckbutton", "wraplength")) != str(max(90, column - 44)):
            style.configure("Site.TCheckbutton", wraplength=max(90, column - 44))
        for hint in hints:
            hint.configure(wraplength=max(100, column - 44))

    def _build_types(self, tab: ttk.Frame) -> None:
        self.types_built = True
        self._render_types(self.type_data)

    def _render_types(self, categories: list[dict]) -> None:
        self.type_data = categories
        if not self.types_built:
            return
        for child in self.types_tab.winfo_children():
            child.destroy()
        tab = self.types_tab
        ttk.Label(tab, style="Hint.TLabel", wraplength=900, text=_(
            "Chaque type de poste est une catégorie dans les résultats. « Recherches » est ce qui est tapé "
            "sur chaque site ; une offre va dans la catégorie si son titre contient un des « mots du titre ». "
            "Si un titre correspond à plusieurs types, le premier de la liste gagne. Sépare par des virgules."
        )).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        for column, text in enumerate([_("Nom"), _("Recherches"), _("Mots du titre")]):
            ttk.Label(tab, text=text, font="RJBold").grid(row=1, column=column, sticky="w")
        tab.columnconfigure(1, weight=1)
        tab.columnconfigure(2, weight=2)
        self.type_rows = []
        for index, category in enumerate(categories):
            name = ttk.Entry(tab, width=22)
            name.insert(0, category["name"])
            searches = tk.Text(tab, height=3, width=30, wrap="word", font="RJText", relief="flat",
                               borderwidth=6)
            searches.insert("1.0", join_list(category["searches"]))
            words = tk.Text(tab, height=3, width=50, wrap="word", font="RJText", relief="flat", borderwidth=6)
            words.insert("1.0", join_list(category["title_words"]))
            row = index + 2
            name.grid(row=row, column=0, sticky="nw", padx=(0, 6), pady=3)
            searches.grid(row=row, column=1, sticky="ew", padx=(0, 6), pady=3)
            words.grid(row=row, column=2, sticky="ew", padx=(0, 6), pady=3)
            ttk.Button(tab, text=_("Supprimer"), command=lambda i=index: self._remove_type(i)).grid(
                row=row, column=3, sticky="n", pady=3)
            self.type_rows.append({"name": name, "searches": searches, "words": words})
        buttons = ttk.Frame(tab)
        buttons.grid(row=len(categories) + 2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(buttons, text=_("+ Ajouter un type de poste"), command=self._add_type).pack(side="left")
        if not any(category["name"].strip().lower() == app_settings.FINTECH_TYPE["name"].lower()
                   for category in categories):
            ttk.Button(buttons, text=_("+ Ajouter le type Fintech"), command=self._add_fintech_type).pack(
                side="left", padx=(8, 0))
            ttk.Label(buttons, style="Hint.TLabel", text=_(
                "paiement, conformité (KYC, AML), fraude, crypto, trading : à mettre avec les fintechs de "
                "l'onglet Entreprises")).pack(side="left", padx=(8, 0))
        self._style_texts()

    def _types_from_form(self) -> list[dict]:
        if not self.types_built:
            return [dict(category) for category in self.type_data]
        return [{"name": row["name"].get().strip(),
                 "searches": split_list(row["searches"].get("1.0", "end")),
                 "title_words": split_list(row["words"].get("1.0", "end"))} for row in self.type_rows]

    def _add_type(self) -> None:
        self._render_types(self._types_from_form() + [{"name": "", "searches": [], "title_words": []}])

    def _add_fintech_type(self) -> None:
        """The ready-made Fintech type, last: the types above keep the titles they already take."""
        fintech = app_settings.FINTECH_TYPE
        self._render_types(self._types_from_form() + [{key: (list(item) if isinstance(item, list) else item)
                                                       for key, item in fintech.items()}])

    def _remove_type(self, index: int) -> None:
        categories = self._types_from_form()
        del categories[index]
        self._render_types(categories)

    # ---- the whole form ----

    def _fill_form(self, settings: dict) -> None:
        self._render_types(settings["categories"])
        self._render_companies(settings["companies"])
        self.check_online_box.configure(variable=self.check_online)
        self.max_years.set(settings["max_experience_years"])
        self.max_age.set(settings["max_age_days"])
        self.keep_days.set(settings["keep_found_days"])
        self.max_pages.set(settings["max_pages"])
        self.seniority.set(join_list(settings["seniority_words"]))
        self.languages.set(join_list(settings["excluded_languages"]))
        self.cities.set(join_list(settings["cities"]))
        self.places.set(join_list(settings["excluded_places"]))
        self.exclude.set(join_list(settings["exclude_words"]))
        self.remote.set(join_list(settings["remote_locations"]))
        self.skills.set(join_list(settings["skills"]))
        self.required.set(join_list(settings["required_words"]))
        self.forbidden.set(join_list(settings["forbidden_words"]))
        self.companies_out.set(join_list(settings["excluded_companies"]))
        self.min_salary.set(settings["min_salary"])
        self.notify.set(settings["notify"])
        self.companies_keep_all.set(settings["companies_keep_all"])
        self.check_online.set(settings["check_online"])
        self.us_remote.set(settings["us_remote"])
        for code, variable in self.country_vars.items():
            variable.set(code in settings["remote_countries"])
        self.backups_to_keep.set(settings["backups_to_keep"])
        for variables, key in ((self.site_vars, "sources"), (self.contract_vars, "contracts"),
                               (self.mode_vars, "work_modes")):
            for name, var in variables.items():
                var.set(settings[key].get(name, True))
        for name, var in self.careerfinders_vars.items():
            var.set(name in settings["careerfinders_categories"])

    def _settings_from_form(self, quiet: bool = False) -> dict | None:
        """The settings as the form shows them; None when a field is wrong (said in a message unless quiet)."""
        settings = app_settings.load()
        try:
            settings["max_experience_years"] = int(self.max_years.get())
            settings["max_age_days"] = int(self.max_age.get())
            settings["keep_found_days"] = int(self.keep_days.get())
            settings["max_pages"] = int(self.max_pages.get())
            settings["min_salary"] = int(self.min_salary.get())
            settings["backups_to_keep"] = int(self.backups_to_keep.get())
        except (tk.TclError, ValueError):
            if not quiet:
                messagebox.showerror(TITLE, _("L'expérience, les jours, les pages et le salaire doivent être des "
                                              "nombres."))
            return None
        categories = self._types_from_form()
        if any(not c["name"] and (c["searches"] or c["title_words"]) for c in categories):
            if not quiet:
                messagebox.showerror(TITLE, _("Donne un nom à chaque type de poste."))
            return None
        settings["categories"] = [c for c in categories if c["name"]]
        settings["companies"] = [c for c in self._companies_from_form() if c["id"]]
        settings["seniority_words"] = split_list(self.seniority.get())
        settings["excluded_languages"] = split_list(self.languages.get())
        settings["cities"] = split_list(self.cities.get())
        settings["excluded_places"] = split_list(self.places.get())
        settings["exclude_words"] = split_list(self.exclude.get())
        settings["remote_locations"] = split_list(self.remote.get())
        settings["skills"] = split_list(self.skills.get())
        settings["required_words"] = split_list(self.required.get())
        settings["forbidden_words"] = split_list(self.forbidden.get())
        settings["excluded_companies"] = split_list(self.companies_out.get())
        settings["sources"] = {name: var.get() for name, var in self.site_vars.items()}
        settings["us_remote"] = self.us_remote.get()
        settings["remote_countries"] = [code for code, variable in self.country_vars.items() if variable.get()]
        settings["contracts"] = {name: var.get() for name, var in self.contract_vars.items()}
        settings["work_modes"] = {name: var.get() for name, var in self.mode_vars.items()}
        settings["careerfinders_categories"] = [name for name, var in self.careerfinders_vars.items() if var.get()]
        settings["notify"] = self.notify.get()
        settings["companies_keep_all"] = self.companies_keep_all.get()
        settings["check_online"] = self.check_online.get()
        settings["theme"] = self.theme
        return settings

    def save_settings(self) -> bool:
        settings = self._settings_from_form()
        if settings is None:
            return False
        app_settings.save(settings)
        self.toast(_("Paramètres enregistrés dans {file}.").format(file=app_settings.SETTINGS_FILE.name))
        return True

    def reset_settings(self) -> None:
        if messagebox.askyesno(TITLE, _("Remettre tous les paramètres par défaut ? "
                                        "(Ils seront enregistrés au prochain « Enregistrer » ou à la recherche.)")):
            self._fill_form(app_settings.DEFAULTS)
