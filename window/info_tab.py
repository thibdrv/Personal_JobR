"""The Information tab: who made the app, how to use it in a few simple steps, and what the Score means."""
import tkinter as tk
import webbrowser
from tkinter import ttk

from i18n import _
from window import theme
from window.common import with_key_name

CONTACT = "thibaud.derville@outlook.fr"  # shown at the top of the tab; a click on it opens the mail app
USA_HEADING = "Travailler pour les États-Unis, même en télétravail"  # the Sites tab links to it
EUROPE_HEADING = "Travailler pour la France ou le Royaume-Uni, même en télétravail"  # same


# The marks of the USA cards: what each line means for you, and its colour (light look, dark look)
MARKS = {"ok": ("✓", "#1a7f37", "#3fb950"), "no": ("✕", "#c62828", "#f85149"),
         "maybe": ("~", "#b26a00", "#e3a008"), "info": ("•", "#1f6fd1", "#4a90e8")}


def usa_columns() -> list[tuple[str, list[tuple[str, str]]]]:
    """The three cards of the USA section: (title, [(mark, line)]), in the chosen language."""
    return [
        (_("Ce qui donne le droit d'y travailler"), [
            ("ok", _("La nationalité américaine")),
            ("ok", _("La carte verte (résident permanent)")),
            ("ok", _("Le visa H-1B : demandé par l'employeur, tiré au sort chaque année, en général avec un "
                     "diplôme du supérieur")),
            ("ok", _("Le visa L-1 : mutation dans une entreprise où tu travailles depuis au moins un an hors des "
                     "États-Unis")),
            ("ok", _("Le visa O-1 : talents reconnus")),
            ("no", _("L'ESTA : il permet de voyager, pas de travailler")),
        ]),
        (_("Ce que dit l'annonce"), [
            ("no", _("« USA only », « Remote - US », « must be located in the US » : il faut vivre aux États-Unis")),
            ("no", _("« No visa sponsorship », « must be authorized to work in the US » : l'entreprise ne "
                     "demandera pas de visa pour toi")),
            ("no", _("« US citizen », « security clearance » : nationalité américaine exigée (presque tous les "
                     "emplois de USAJOBS)")),
            ("maybe", _("« Visa sponsorship available » : elle peut demander un visa, mais c'est long (plusieurs "
                        "mois)")),
            ("ok", _("« Worldwide », « EMEA », « Europe » : ouvert depuis Chypre")),
        ]),
        (_("Depuis Chypre, sans visa"), [
            ("ok", _("Indépendant (« contractor ») : tu factures ton travail et tu remplis le formulaire W-8BEN "
                     "(tu n'es pas résident fiscal américain)")),
            ("ok", _("Tu déclares ces revenus à Chypre, avec ton impôt et ton assurance sociale")),
            ("ok", _("Ou une société t'emploie à Chypre pour l'entreprise (« employer of record » : Deel, Remote, "
                     "Oyster…)")),
            ("info", _("Décalage horaire : 7 heures avec New York, 10 avec la Californie ; les réunions tombent "
                       "souvent le soir")),
            ("info", _("Ni assurance santé ni congés payés, et souvent un tarif plus bas que le salaire affiché")),
        ]),
    ]


def europe_columns() -> list[tuple[str, list[tuple[str, str]]]]:
    """The three cards of the France and UK section, like usa_columns."""
    return [
        (_("France"), [
            ("ok", _("Citoyen de l'Union européenne : tu peux travailler pour une entreprise française sans visa")),
            ("no", _("« Résider en France », « basé en France », « must be located in France » : il faut y habiter")),
            ("maybe", _("Salarié en vivant à Chypre : possible, mais l'employeur doit alors cotiser à Chypre (on "
                        "cotise là où l'on travaille), et beaucoup refusent")),
            ("info", _("Décalage horaire : 1 heure, Paris a une heure de moins que Chypre")),
        ]),
        (_("Royaume-Uni"), [
            ("no", _("Depuis le Brexit, il faut un visa pour vivre et travailler au Royaume-Uni, même pour un "
                     "citoyen européen")),
            ("ok", _("Sauf avec la nationalité britannique ou irlandaise, ou le statut de résident (settled ou "
                     "pre-settled status) obtenu en y vivant avant 2021")),
            ("no", _("« Right to work in the UK », « UK residents only », « UK-based » : il faut y vivre avec ce "
                     "droit")),
            ("maybe", _("Le visa Skilled Worker : demandé par l'employeur, avec un salaire minimum élevé")),
            ("info", _("Décalage horaire : 2 heures avec Londres")),
        ]),
        (_("Depuis Chypre, pour les deux"), [
            ("ok", _("« Remote - EMEA », « Europe », « Worldwide » : ouvert depuis Chypre")),
            ("ok", _("Indépendant : tu factures depuis Chypre, sans TVA chypriote sur la facture d'une entreprise "
                     "(c'est elle qui la déclare)")),
            ("ok", _("Tu déclares ces revenus à Chypre, avec ton impôt et ton assurance sociale")),
            ("ok", _("Ou une société t'emploie à Chypre pour l'entreprise (« employer of record » : Deel, Remote, "
                     "Oyster…)")),
        ]),
    ]


def info_sections() -> list[tuple[str, list]]:
    """(heading, paragraphs) of the Information tab, in the chosen language. A paragraph that is a list is a row
    of cards (usa_columns, europe_columns)."""
    return [
        (_("À propos"), [
            _("Retrieve Job a été créée par Thibaud. Pour la moindre question, ou s'il manque quelque chose, "
              "écris-moi : {email}").format(email=CONTACT),
        ]),
        (_("À quoi sert Retrieve Job ?"), [
            _("Retrieve Job cherche pour toi les offres d'emploi à Chypre sur une quinzaine de sites, écarte celles "
              "qui ne te conviennent pas et range les autres dans l'onglet Résultats et dans le fichier Excel "
              "results/jobs.xlsx."),
        ]),
        (_("Pour commencer, en 4 étapes"), [
            _("1. Postes : écris les métiers que tu cherches. « Recherches » est ce qui est tapé sur les sites ; "
              "les « Mots du titre » décident dans quelle catégorie va une offre."),
            _("2. Expérience et villes, Autres filtres : dis ce que tu acceptes (années d'expérience, villes, langues "
              "exigées, contrats, salaire minimum…). Une offre qui ne précise pas un point est gardée."),
            _("3. Sites et Entreprises : coche les sites à lire et ajoute les pages carrières des entreprises qui "
              "t'intéressent."),
            _("4. Clique sur « Lancer la recherche », en bas de la fenêtre. La première fois, compte 5 à 15 minutes ; "
              "les suivantes sont plus rapides."),
            _("Le bouton est vert pour lancer la recherche, rouge pour l'arrêter pendant qu'elle tourne."),
            _("Enregistre tes réglages avec « Enregistrer les paramètres » (ou Ctrl+S). Si tu quittes sans "
              "enregistrer, l'application te le rappelle."),
        ]),
        (_("Lire les résultats"), [
            _("Les offres trouvées par la dernière recherche sont en jaune. Les filtres au-dessus du tableau et la case "
              "« Rechercher » (qui lit aussi les descriptions) t'aident à trouver ce que tu veux."),
            _("Clique sur une offre pour lire sa description, double-clique pour l'ouvrir dans ton navigateur, "
              "fais un clic droit pour les autres choix."),
            _("Le menu Statut suit tes candidatures : À voir, Postulé, Entretien, Refusé, Pas intéressé. La ligne prend "
              "la couleur du statut. Ctrl+Z annule le dernier changement."),
            _("« Ouvrir dans Excel » ouvre jobs.xlsx : les mêmes offres, plus une feuille Résumé. Ferme Excel avant de "
              "changer un statut dans l'application."),
            _("Raccourcis : Ctrl+F va dans la case « Rechercher » (Échap la vide). Dans le tableau, les touches 1 à 5 "
              "donnent un statut aux offres sélectionnées (1 À voir, 2 Postulé, 3 Entretien, 4 Refusé, 5 Pas "
              "intéressé), 0 l'efface et Suppr les met en « Pas intéressé »."),
            _("Le menu « Vues » garde tes combinaisons de filtres (par exemple « Data à Limassol ») pour les retrouver "
              "en un clic. L'application se souvient aussi, d'une fois sur l'autre, de tes filtres, de ton tri, de "
              "l'onglet ouvert et de la taille de la fenêtre."),
        ]),
        (_("Le Score, c'est quoi ?"), [
            _("Le Score dit combien de tes compétences l'offre mentionne. Ta liste de compétences est dans l'onglet "
              "« Autres filtres », champ « Compétences (Score) »."),
            _("L'application lit le titre et la description de l'offre. Chaque compétence trouvée ajoute ses points "
              "(1, ou le poids que tu lui donnes), une seule fois même si le mot revient souvent. Le mot doit être "
              "entier : « java » ne compte pas dans « javascript ». Les majuscules ne changent rien."),
            _("Exemple : avec la liste « python, sql, excel, french », une offre qui demande « SQL, Excel et Python » "
              "a un Score de 3."),
            _("Pour qu'une compétence compte plus, écris son poids après deux-points : avec « python:3, sql:2, excel », "
              "Python vaut 3 points, SQL 2 et Excel 1. La même offre a alors un Score de 6. Les anciennes offres "
              "prennent tes nouveaux poids à la recherche suivante."),
            _("Clique sur le titre de la colonne Score pour voir d'abord les offres qui te correspondent le mieux. "
              "Quand tu cliques sur une offre, les compétences trouvées s'affichent sous le tableau."),
            _("Bon à savoir : un mot présent dans presque toutes les offres (« english » à Chypre) ne départage rien : "
              "tu peux le retirer de ta liste. Une offre dont la page n'a pas pu être lue n'est notée que sur son "
              "titre."),
        ]),
        (_(USA_HEADING), [
            _("Une offre « USA only » ou « Remote - US » est réservée aux personnes qui vivent aux États-Unis et "
              "qui ont le droit d'y travailler. Le télétravail n'y change rien : l'employeur doit te déclarer, te "
              "payer et t'assurer selon les lois américaines."),
            usa_columns(),
            _("Dans l'application : la colonne États-Unis de l'onglet Sites (get.it) et la case « Télétravail réservé "
              "aux USA » ajoutent ces offres. Décoche-les si tu n'as pas le droit de travailler aux États-Unis : "
              "les offres ouvertes à l'Europe restent."),
            _("Ces informations sont générales et peuvent changer : les règles officielles sont sur uscis.gov et "
              "travel.state.gov."),
        ]),
        (_(EUROPE_HEADING), [
            _("Une offre « UK Only » ou « Remote - France » est en général réservée aux personnes qui vivent dans ce "
              "pays : comme pour les États-Unis, le télétravail n'y change rien. Une offre ouverte à l'Europe "
              "(« EMEA », « Europe ») se fait depuis Chypre."),
            europe_columns(),
            _("Dans l'application : les cases « Télétravail réservé à la France » et « Télétravail réservé au "
              "Royaume-Uni » de la colonne Télétravail de l'onglet Sites ajoutent ces offres ; leur zone est France "
              "ou Royaume-Uni dans Résultats, et leur fiche dit en rouge quand il faut y vivre. Décoche-les si tu ne "
              "peux pas t'y installer."),
            _("Ces informations sont générales et peuvent changer : les règles officielles sont sur service-public.fr "
              "et gov.uk."),
        ]),
        (_("Statistiques"), [
            _("L'onglet Statistiques résume tes offres et tes candidatures en quatre sous-onglets : vue d'ensemble, "
              "offres, candidatures et salaires. Passe la souris sur une barre pour voir sa valeur."),
            _("La couleur d'une barre suit sa valeur, comparée à la plus haute barre du graphique : anthracite et "
              "rouge pour les plus faibles, orange au milieu, vert puis vert clair pour les plus élevées."),
            _("Le bouton « Exporter en PDF » enregistre un rapport de ces statistiques, pour la période choisie, dans "
              "le dossier results, et l'ouvre."),
        ]),
        (_("Recherche automatique et sauvegardes"), [
            _("Dans l'onglet Recherche, programme une recherche tous les X jours ou certains jours de la semaine, à "
              "l'heure de ton choix. L'ordinateur doit être allumé à cette heure-là."),
            _("Avant chaque recherche, une copie de jobs.xlsx est gardée. « Restaurer… » remet une ancienne copie en "
              "place si besoin."),
        ]),
        (_("Réglages"), [
            _("Le bouton Réglages, en haut à droite, change la taille du texte, la hauteur des lignes, le thème clair "
              "ou sombre et la langue (français, anglais, grec)."),
        ]),
        (_("En cas de souci"), [
            _("« jobs.xlsx est ouvert dans Excel » : ferme le fichier dans Excel, puis recommence."),
            _("Un site ne donne plus d'offres : il a peut-être changé. Décoche-le dans l'onglet Sites en attendant."),
            _("Si la fenêtre ralentit, se bloque ou affiche une erreur, les détails sont notés dans le dossier "
              ".cache (slow.log, freeze.log et errors.log) : ils aident à trouver la cause."),
        ]),
    ]


class InfoTab:
    """The Information tab of the app window. Part of App (app.py)."""

    def _build_info(self, tab: ttk.Frame) -> None:
        """One text block, with its own scroll bar: one widget to draw instead of thirty labels."""
        ink = getattr(self, "text_colors", ("#ffffff", "#1c1c1c"))[1]
        text = self.info_text = tk.Text(tab, wrap="word", relief="flat", borderwidth=0, highlightthickness=0,
                                        padx=4, pady=2, font="RJText", cursor="arrow", background=self.background,
                                        foreground=ink, spacing1=2, spacing3=2)
        scroll = ttk.Scrollbar(tab, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        text.tag_configure("heading", font="RJSection", spacing1=16, spacing3=4)
        text.tag_configure("first", spacing1=0)  # no space above the first heading
        cards: list[tuple[tk.Frame, list[tk.Label]]] = []
        for number, (heading, paragraphs) in enumerate(info_sections()):
            text.insert("end", heading + "\n", ("all", "heading", *(() if number else ("first",))))
            for paragraph in paragraphs:
                if isinstance(paragraph, list):  # cards side by side, inside the text
                    cards.append(self._cards(text, paragraph))
                    text.window_create("end", window=cards[-1][0], pady=6)
                    text.insert("end", "\n", "all")
                else:
                    text.insert("end", with_key_name(paragraph) + "\n", "all")
        start = text.search(CONTACT, "1.0", stopindex="end")
        if start:  # the address works as a link: a click opens a new mail to it
            text.tag_add("link", start, f"{start}+{len(CONTACT)}c")
            text.tag_configure("link", foreground="#4a90e8" if self.theme == "dark" else "#1f6fd1", underline=True)
            text.tag_bind("link", "<Button-1>", lambda e: webbrowser.open(f"mailto:{CONTACT}"))
            text.tag_bind("link", "<Enter>", lambda e: text.configure(cursor="hand2"))
            text.tag_bind("link", "<Leave>", lambda e: text.configure(cursor="arrow"))
        text.configure(state="disabled")

        def margin(event) -> None:  # lines no longer than is easy to read, on a wide window
            text.tag_configure("all", rmargin=max(0, event.width - 1000))
            column = (min(event.width, 1000) - 20 - 2 * 10) // 3  # the cards: three columns, 10 px apart
            for _box, labels in cards:
                for label in labels:  # each card: 12 px inside on each side, and the mark before each line
                    label.configure(wraplength=max(120, column - 24 - (2 if label.is_title else 26)))
        text.bind("<Configure>", margin)

    def _cards(self, text: tk.Text, columns: list) -> tuple[tk.Frame, list[tk.Label]]:
        """A row of cards (title, then lines with a coloured mark), drawn in the colours of the look."""
        colors = theme.PALETTES[self.theme]
        dark = self.theme == "dark"
        box = tk.Frame(text, background=colors["bg"])
        labels: list[tk.Label] = []
        for column, (title, lines) in enumerate(columns):
            box.columnconfigure(column, weight=1, uniform="cards")
            card = tk.Frame(box, background=colors["field"], highlightthickness=1,
                            highlightbackground=colors["border"], padx=12, pady=10)
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 10, 0))
            heading = tk.Label(card, text=title, font="RJBold", background=colors["field"], foreground=colors["text"],
                               justify="left", anchor="w", wraplength=240)
            heading.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
            heading.is_title = True
            labels.append(heading)
            for row, (kind, line) in enumerate(lines, start=1):
                mark, light, dark_color = MARKS[kind]
                tk.Label(card, text=mark, font="RJBold", background=colors["field"],
                         foreground=dark_color if dark else light).grid(row=row, column=0, sticky="nw", pady=2)
                label = tk.Label(card, text=line, font="RJText", background=colors["field"],
                                 foreground=colors["text"], justify="left", anchor="w", wraplength=216)
                label.grid(row=row, column=1, sticky="w", padx=(6, 0), pady=2)
                label.is_title = False
                labels.append(label)

        def wheel(event) -> str:  # the wheel over a card scrolls the text, as anywhere else in it
            up = event.num == 4 or getattr(event, "delta", 0) > 0
            text.yview_scroll(-4 if up else 4, "units")
            return "break"
        widgets = [box]
        while widgets:
            widget = widgets.pop()
            widgets += widget.winfo_children()
            for event_name in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(event_name, wheel)
        return box, labels

    def show_info(self, heading: str) -> None:
        """Opens the Information tab at one of its headings (given in French, as in info_sections)."""
        self.notebook.select(self.info_tab)
        self.root.after(80, lambda: self._scroll_info(_(heading)))

    def _scroll_info(self, heading: str) -> None:
        text = getattr(self, "info_text", None)
        if text is None or not text.winfo_exists():
            return
        start = text.search(heading, "1.0", stopindex="end")
        if start:
            text.yview(start)
