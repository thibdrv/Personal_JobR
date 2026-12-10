# Retrieve Job

> **English**: a free desktop app that collects job offers from 20 job sites and company careers pages, keeps the ones that fit you (job type, city, experience, languages, contract, salary…) and puts them in one Excel file. Go through them in the app, add statuses and notes, see statistics. The interface is in French, English or Greek (Settings menu at the top right). Run `app.py` with Python 3.10+.

Une application qui cherche les offres d'emploi qui te correspondent sur plusieurs sites et les range dans un seul fichier Excel. Tu peux aussi les parcourir directement dans sa fenêtre : lire l'offre, noter ta candidature, voir tes statistiques. Elle est gratuite : pas de compte, pas de clé, pas d'abonnement. Elle existe en français, en anglais et en grec (menu « Réglages » en haut à droite).

Sites lus :

| Site | Ce qu'il apporte |
|---|---|
| Ergodotisi.com, CyprusJobs.com, CyprusWork.com | Offres à Chypre |
| Kariera.com.cy | Offres à Chypre (les 5 plus récentes par recherche) |
| FxCareer.eu | Offres forex et fintech, surtout à Limassol |
| EURES | Le portail emploi de l'Union européenne : offres à Chypre, souvent publiées par le service public de l'emploi |
| Workable | Toutes les entreprises qui recrutent à Chypre avec Workable (plus de 400 offres : Freedom24, Libertex, Nuvei…) |
| CareerFinders.com.cy | Cabinet de recrutement : toutes les offres des catégories choisies (Data Analysis, FinTech, Forex, Online Gaming, IT…) |
| EmeraldZebra.cy | Cabinet de recrutement fintech, tech, finance et iGaming : toutes ses offres |
| Entreprises suivies | Les pages carrières d'entreprises que tu choisis (FxPro, Wolt, Capital.com, Playtech… et celles que tu ajoutes) |
| Djinni | Postes tech : à Chypre, et surtout en télétravail ouverts à l'Europe (décoché par défaut) |
| Relocate.me | Postes avec aide à la relocalisation ; il en publie peu à Chypre |
| RemoteOK, Jobicy, Remotive, We Work Remotely | Offres en télétravail ouvertes à l'Europe ou au monde entier |
| Himalayas | Offres en télétravail ouvertes aux personnes qui vivent à Chypre, et aux États-Unis, en France ou au Royaume-Uni si leur case « Télétravail réservé à… » est cochée (décoché par défaut) |
| Jobgether | Offres en télétravail ouvertes à Chypre, et aux pays cochés comme pour Himalayas. Lu par son API publique, faite pour être lue par des programmes (sans clé, autorisée par son robots.txt) |
| Working Nomads | Offres en télétravail (sa liste publique, une trentaine d'offres récentes) |
| CryptoJobsList | Offres crypto, web3 et fintech en télétravail |
| EuroTechJobs | Postes tech en Europe : ses offres à Chypre |
| get.it | Offres en télétravail aux États-Unis, par son flux RSS |
| TreballAndorra | Offres sur place en Andorre (en catalan ou en espagnol), par son flux RSS ; ses offres récentes, lues une fois par recherche |
| Workable Andorra | Les entreprises qui recrutent en Andorre avec Workable |
| AndorraTools | Les offres des portails andorrans réunies sur une page (BuscoFeina, Enxampa…) ; l'application n'ouvre jamais les pages de BuscoFeina et d'Enxampa, qui interdisent les programmes |
| Turijobs | Hôtels et restaurants en Andorre (en espagnol) ; seulement sa première page d'offres en Andorre, son robots.txt écartant les programmes des suivantes |

Djinni et Himalayas sont décochés au départ dans l'onglet Sites : ils apportent surtout des offres 100 % en télétravail, plusieurs centaines à la première recherche. Coche-les si tu en veux, et filtre-les ensuite par site ou par mode de travail dans l'onglet Résultats.

Les réglages par défaut visent un profil junior à Chypre (data, développement web, postes en français / vente / support), mais tout se change dans la fenêtre.

## Installation

**Le plus simple (Windows)** : télécharge `RetrieveJob-windows.zip` dans la page *Releases* du dépôt GitHub, décompresse-le dans un dossier à toi (par exemple `Documents\Retrieve Job`) et double-clique sur `RetrieveJob.exe`. Rien d'autre à installer. Garde le `.exe` avec son dossier `_internal` (l'application est un dossier plutôt qu'un seul fichier : elle s'ouvre ainsi bien plus vite, sans se décompresser à chaque lancement). Elle range ses résultats et ses paramètres dans ce dossier. Le programme n'est pas signé (un certificat de signature est payant), donc :
- Windows peut afficher « Windows a protégé votre ordinateur » la première fois : clique sur « Informations complémentaires » puis « Exécuter quand même ».
- Si le **Contrôle intelligent des applications** (Smart App Control) de Windows 11 est activé, il bloque le programme sans proposer de l'ouvrir. Utilise alors la version Python ci-dessous, qui n'est pas concernée.

**Le plus simple (Linux)** : télécharge `RetrieveJob-linux.tar.gz` dans la même page *Releases*, décompresse-le dans un dossier à toi, puis lance le programme depuis un terminal ouvert dans ce dossier :
```
tar xzf RetrieveJob-linux.tar.gz
./RetrieveJob/RetrieveJob
```
Rien d'autre à installer (Python et la fenêtre sont dedans). Il marche sur les Linux de 2022 et plus récents (Ubuntu 22.04, Debian 12, Fedora 36…). Selon ton gestionnaire de fichiers, un double-clic sur `RetrieveJob` peut aussi l'ouvrir. Pour la notification de fin de recherche, `notify-send` doit être installé (il l'est en général).

**Avec Python (Windows, Mac, Linux)** :

1. Installe **Python 3.10 ou plus récent** depuis [python.org](https://www.python.org/downloads/). Sous Windows, coche « Add python.exe to PATH » pendant l'installation.
   - Sous Linux (Ubuntu, Debian…), installe aussi la fenêtre et les environnements Python : `sudo apt install python3-tk python3-venv`.
2. Télécharge le projet : sur GitHub, bouton vert **Code** → **Download ZIP**, puis décompresse-le où tu veux. Ou, si tu as Git : `git clone` suivi de l'adresse du dépôt.
3. Double-clique sur **`Retrieve Job.pyw`** (Windows) : l'application s'ouvre directement, sans fenêtre noire. `app.py` marche aussi, mais Windows l'ouvre d'abord dans une console, puis l'application redémarre sans elle (Python démarre deux fois, un peu plus lent). Ou, dans un terminal ouvert dans ce dossier : `python app.py` (`python3 app.py` sur Mac et Linux). La première fois, l'application installe ce qu'il lui faut dans le dossier `.venv` (environ une minute).

Pour mettre à jour, télécharge la nouvelle version et remplace les fichiers du programme. Tes résultats (`results`), tes réglages (`settings.json`) et la liste des offres déjà vues (`.cache`) ne font pas partie du téléchargement : garde-les.

## Utilisation

L'onglet **Informations** de l'application explique simplement comment l'utiliser, et ce qu'est le **Score** : les points des compétences (onglet *Autres filtres*, champ « Compétences (Score) ») que l'offre cite dans son titre ou sa description, 1 point par compétence trouvée, ou le poids que tu lui donnes (`python:3, sql:2, excel` : Python vaut 3 points, SQL 2, Excel 1). Il explique aussi ce qu'il faut pour travailler pour les États-Unis, la France, le Royaume-Uni ou en Andorre, même en télétravail : une rubrique par pays, en cartes (ce qui donne le droit d'y travailler, ce que dit l'annonce, comment le faire depuis Chypre).

L'onglet est rangé en cinq parties : **Bien démarrer**, **Utiliser l'application**, **Travailler à l'étranger**, **Les sites** et **Aide**.
- **Le sommaire**, à gauche, liste les parties et leurs rubriques : un clic (ou les flèches du clavier) y va.
- **Le fil d'Ariane**, en haut (« Informations › Travailler à l'étranger › Travailler en Andorre »), dit où tu lis et suit le défilement. Un clic sur la partie ou la rubrique ouvre un sous-menu avec les autres, pour y aller ; un clic sur « Informations » remonte au début.
- **Les sites que l'application ne lit pas** (partie Les sites) : Glassdoor, LinkedIn, Indeed, Bazaraki, les sites andorrans… rangés en trois cartes selon la raison (ils bloquent les programmes, leur robots.txt l'interdit, leurs conditions d'utilisation l'interdisent).

1. Règle tes paramètres dans les onglets (voir plus bas), puis clique sur le bouton vert **Lancer la recherche**. Pendant la recherche, il devient rouge : **Arrêter la recherche**.
2. La barre en bas montre l'étape en cours, le temps écoulé et le temps restant estimé (calculé à partir des recherches précédentes, puis de la vitesse de lecture des offres). Le détail s'affiche dans l'onglet **Recherche**, avec le temps mis par chaque site. Une recherche a trois étapes : chercher sur les sites, lire chaque nouvelle offre, puis vérifier que les offres déjà dans le fichier sont encore en ligne.
3. À la fin, une notification indique le nombre de nouvelles offres, et l'onglet **Résultats** les montre en jaune. Si tu es dans une autre fenêtre, le bouton de l'application clignote dans la barre des tâches. La notification n'apparaît que si les notifications sont activées dans Windows (*Paramètres → Système → Notifications*).

Une recherche prend quelques minutes ; la toute première est plus longue, car toutes les offres sont nouvelles. Les sites sont interrogés en même temps, chacun avec des pauses pour ne pas le surcharger.

### L'onglet Résultats

Toutes les offres du fichier, les nouvelles en jaune, les expirées en gris.
- Filtre par catégorie, statut, **zone** (Chypre, Europe / monde, États-Unis, France, Royaume-Uni, Andorre), **ville**, **expérience** (junior, 0+ an, 1+ an…), site, mode de travail (sur place, hybride, télétravail) ou contrat, cherche un mot, coche « Nouvelles seulement » ou décoche « Masquer les expirées ». Le choix « (non précisé) » montre les offres qui ne disent rien sur ce point. « Tout afficher » enlève tous les filtres.
- **Le filtre Ville** propose chaque lieu séparément, les plus fréquents en premier : « Limassol » garde aussi « Nicosia, Limassol, Cyprus » et « Europe, Limassol ». Les écritures d'un même lieu sont réunies (Larnaka et Larnaca, USA et United States), et une ville de Chypre compte aussi pour « Cyprus ».
- **Le nombre d'offres** affichées s'écrit en gras en haut à droite (« 277 / 1523 offres » quand des filtres en cachent, sinon « 1523 offres ») et suit chaque filtre.
- **La recherche lit aussi les descriptions** (case « aussi dans les descriptions », décoche-la pour ne chercher que dans le tableau) : chercher « python » trouve les offres qui demandent Python même si le titre ne le dit pas. Les mots cherchés sont surlignés dans la description. **Les accents ne comptent pas** (« developpeur » trouve « Développeur »), des guillemets cherchent une expression exacte (`"data analyst"`) et un signe moins écarte un mot (`-senior`, `-"night shift"`) ; l'aide s'affiche en passant la souris sur la case.
- Devant chaque offre, **une pastille de couleur pour sa catégorie** (les mêmes couleurs que dans Excel) et **un badge pour son statut** : jaune À voir, bleu Postulé, vert Entretien, rouge Refusé, gris Pas intéressé. Le statut est aussi écrit dans sa colonne, et **la ligne entière prend une teinte pâle** : bleue pour Postulé, verte pour Entretien, rouge pour Refusé, grise pour Pas intéressé (le jaune des nouvelles offres passe avant).
- **Des badges de couleur dans le tableau** : la zone (bleu Chypre, violet Andorre, rouge États-Unis, indigo France, orange Royaume-Uni, vert Europe / monde), le contrat (temps plein, temps partiel, stage, contrat / freelance), le mode de travail (vert télétravail, ambre hybride, gris sur place) et le Score, d'autant plus vert qu'il est proche des meilleurs Scores de tes offres (pas de badge pour 0). Un clic, un clic droit ou la molette sur un badge agissent sur la ligne en dessous.
- **Quand la liste est vide**, un message dit pourquoi : pas encore d'offre (avec un bouton vers l'onglet Recherche), toutes les offres expirées et masquées, ou des filtres qui cachent tout. Dans ce dernier cas, il dit quel filtre retirer pour en voir le plus (« Sans « Zone : Andorre », il y en aurait 7 ») et propose de le retirer, de chercher aussi dans les descriptions, ou de tout afficher.
- Clique sur un titre de colonne pour trier (un second clic inverse l'ordre). Trier par **Score** montre d'abord les offres qui citent le plus de tes compétences.
- Clique sur une offre pour **lire sa description** en dessous du tableau (la séparation se déplace à la souris). Pour les offres trouvées avant cette version, clique sur « Charger la description ».
- **La fiche de l'offre**, sous le tableau : son titre (un clic l'ouvre), l'entreprise, la ville et le site, des étiquettes (Score, statut, nouvelle, republiée, expirée, catégorie, mode, contrat, expérience), son salaire **comparé à la médiane de sa catégorie** (« 1 875 € par mois · 9 % au-dessus de la médiane des offres « french / sales / support » (1 725 €, 66 offres) » ; un salaire en dollars ou en livres est converti en euros au taux du jour : « ≈ 2 273 € (2 000–3 000 $) » ; sans comparaison quand moins de 3 offres de la catégorie donnent un salaire), ses dates, et sa description découpée en paragraphes (Responsibilities, Requirements, Benefits… en gras, une puce par ligne), avec tes compétences trouvées surlignées en vert.
- **Les alertes États-Unis, Royaume-Uni et France**, dans la fiche, quand la description les mentionne : en rouge, « Nationalité américaine exigée » (US citizen, security clearance, green card), « Pas de visa proposé » (no visa sponsorship), « Il faut vivre et pouvoir travailler aux USA » (must be located in the US, authorized to work in the US), « Il faut vivre et pouvoir travailler au Royaume-Uni » (right to work in the UK, UK residents only), « Il faut vivre en France » (must be based in France, résider en France), « Il faut un permis de travail en Andorre » (permís de treball i residència, permiso de trabajo) ; en orange, les horaires américains demandés, avec le décalage avec Chypre (« Horaires de New York (7 h de décalage avec Chypre) », Chicago 8 h, Denver 9 h, Californie 10 h).
- **Les filtres actifs en étiquettes** au-dessus du tableau (« Site : Djinni ✕ », « « python » ✕ ») : un clic sur une étiquette retire ce filtre.
- Ce que tu viens de faire (statut, note, vue, lien copié, annulation, paramètres enregistrés) s'affiche quelques secondes dans une **bulle** en bas à droite.
- Double-clique sur une offre pour l'ouvrir dans ton navigateur.
- Sélectionne une ou plusieurs offres (Ctrl+clic ou Maj+clic) et choisis un statut dans le menu **Statut** : À voir, Postulé, Entretien, Refusé, Pas intéressé, ou « Effacer le statut ». Il est enregistré dans `jobs.xlsx`.
- **Clic droit sur une offre** : l'ouvrir, changer son statut, copier son lien, annuler, actualiser.
- `F5` actualise la liste (après avoir modifié `jobs.xlsx` dans Excel, par exemple).
- **Raccourcis** : `Ctrl+F` va dans la case Rechercher (`Échap` la vide) ; dans le tableau, les touches `1` à `5` donnent un statut aux offres sélectionnées (1 À voir, 2 Postulé, 3 Entretien, 4 Refusé, 5 Pas intéressé), `0` l'efface, `Suppr` les met en « Pas intéressé ». Sur Mac, `Cmd` remplace `Ctrl`.
- **Vues** : le menu « Vues » enregistre la combinaison de filtres et le tri du moment sous un nom (par exemple « Data à Limassol »), pour la retrouver en un clic ; il permet aussi d'en supprimer une. Les vues sont gardées dans `views.json`, à côté de `settings.json`.
- **L'application se souvient** d'une fois sur l'autre de tes filtres, de ton tri, de l'onglet ouvert, de la taille et de la place de la fenêtre (même agrandie), de la période et du sous-onglet de Statistiques (dans `.cache/window.json`). Les filtres sont gardés sous leur nom français : ils marchent encore après un changement de langue.
- Écris une **note** (« contact : Maria », « salaire à négocier »…) puis « Enregistrer la note » ou Entrée : elle va dans la colonne Notes.
- **Annuler** (ou `Ctrl+Z` hors d'un champ de texte) reprend le dernier changement de statut ou de note, jusqu'à 20 en arrière, dans l'application et dans `jobs.xlsx`.

### L'onglet Statistiques

En haut, choisis la **période** : dernière semaine, 2 ou 3 dernières semaines, 30 derniers jours, 3 derniers mois ou tout. Elle vaut pour tous les graphiques (les offres trouvées pendant la période, les candidatures dont le statut a été choisi pendant la période). Puis quatre sous-onglets, un rôle chacun, sans graphique en double :
- **Vue d'ensemble** : une phrase qui résume les derniers jours (« Ces 7 derniers jours : 128 offres trouvées (▲ +12 par rapport aux 7 jours d'avant) · sur la période : 10 candidatures envoyées, 2 entretiens · 2 offres à voir »), les chiffres clés, et les offres trouvées par semaine, avec sous chaque semaine le **nombre de recherches** lancées (et terminées) cette semaine-là. En dessous, **Limassol, Nicosie et Larnaca** côte à côte sur la période : nombre d'offres, part de toutes les offres, salaire moyen et salaire médian (sur les offres qui donnent un salaire, dont le nombre est indiqué).
- **Offres** : une phrase « à retenir » (« Djinni apporte 37 % des offres · 61 % en télétravail · french / sales / support : +321 offres en 2 semaines »), le mode de travail, la zone (Chypre, Europe / monde, États-Unis) et l'expérience demandée en une barre découpée chacun, les catégories semaine par semaine (un tableau coloré, avec le total), ce que chaque site t'apporte (offres gardées, part, offres trouvées à la dernière recherche avant tes filtres, date de sa dernière offre, durée : un site qui ne trouve rien peut être décoché), les entreprises qui recrutent le plus et les offres par ville.
- **Candidatures** : offres à voir, candidatures envoyées, entretiens, taux de réponse ; tes candidatures par statut et par semaine (d'après la date du statut) ; **les réponses par zone** : candidatures, entretiens, refus et taux de réponse à Chypre, en Europe / monde et aux États-Unis, pour voir où tes candidatures marchent le mieux.
- **Salaires** : salaire médian, nombre d'offres qui donnent un salaire et part de celles qui payent au moins ton salaire minimum (réglé dans *Autres filtres*) ; pour chaque catégorie et chaque ville, la fourchette des salaires (du plus bas au plus haut, avec un point sur la médiane ; en gris quand elle repose sur moins de 3 offres) ; les offres par tranche de salaire, avec une ligne à ton minimum ; les 10 offres les mieux payées (double-clic pour en ouvrir une).

Les chiffres clés sont dans des cartes à bord coloré ; celle des 7 derniers jours dit aussi si c'est plus ou moins que les 7 jours d'avant (en vert ou en rouge). Chaque barre donne son nombre et sa part du graphique, par exemple « 172 · 55 % ». Les graphiques par semaine commencent à la première semaine qui a des offres (6 mois au plus) et donnent le chiffre de chaque semaine, avec en dessous son **évolution par rapport à la semaine d'avant** (▲ +34 en vert, ▼ -97 en rouge, = si c'est pareil). Les semaines y sont comptées entières, même quand la période commence en milieu de semaine ; la semaine en cours est signalée en passant la souris. L'historique garde les 500 dernières recherches terminées (dans `.cache/history.json`) ; une recherche arrêtée avant la fin n'y est pas comptée. Les versions précédentes n'en gardaient que 20 : pour les semaines plus anciennes que cet historique, le nombre de recherches n'est pas affiché. Les noms sont écrits en entier (coupés avec « … » seulement s'ils sont vraiment trop longs, et donnés en entier en passant la souris). **Un clic** sur une catégorie, un site, une ville, une entreprise, un mode de travail ou un statut ouvre l'onglet Résultats avec seulement ces offres (le bouton « Tout afficher » les remet toutes). Les sous-onglets défilent quand leurs graphiques ne tiennent pas dans la fenêtre. Un graphique vide dit quoi faire pour le remplir (lancer une recherche, choisir un statut, une période plus longue).

La couleur d'une barre suit sa valeur, comparée à la plus haute barre du graphique, sur un dégradé continu : anthracite et rouge pour les plus faibles, orange sable au milieu, olive, vert puis vert clair pour les plus élevées (une légende le rappelle en haut de l'onglet ; en thème sombre, le dégradé part d'un gris plus clair, car une barre anthracite ne se verrait pas). Passe la souris sur une barre pour voir sa valeur. Le taux de réponse compte les offres en « Entretien » ou « Refusé » parmi celles où tu as postulé.

**Exporter en PDF** (à côté de la période) enregistre un rapport de ces statistiques pour la période choisie dans `results/rapport_2026-12-04_11-30.pdf` et l'ouvre : chiffres clés, offres par semaine, les trois villes, catégories, sites, salaires, candidatures. Edge (toujours là sous Windows) ou Chrome le fabrique en arrière-plan, sans s'ouvrir ; sans eux, le rapport s'ouvre dans le navigateur, à enregistrer en PDF avec `Ctrl+P`.

Les salaires comptés sont ceux des offres qui en donnent un (brut par mois ; pour une fourchette, son milieu). Les salaires en dollars et en livres sont convertis en euros au taux du jour de la Banque centrale européenne, relevé à chaque recherche (`.cache/rates.json` ; un taux approché avant la première recherche). Chaque barre indique sur combien d'offres elle repose, par exemple « 1 850 € (12) » : une médiane sur 2 offres est une indication, pas une règle. Les quartiers sont rattachés à leur ville (Strovolos à Nicosie, Ypsonas à Limassol…). Utile pour savoir quoi demander en entretien.

### Les offres republiées

Une offre qui revient — même titre, même entreprise, nouveau lien — alors que la première a expiré ou a quitté le fichier est gardée et marquée **republiée**, avec la date où elle avait été vue la première fois (colonne Republiée, `↻` devant son titre, étiquette dans sa fiche). C'est souvent le signe d'un poste difficile à pourvoir : une bonne occasion de postuler. Tant que la première est encore en ligne, la nouvelle est un simple doublon (la même offre sur un autre site) et n'est pas ajoutée. La recherche se souvient des offres vues pendant 400 jours (`.cache/offers_seen.json`).

### Les offres expirées

À chaque recherche, l'application vérifie que les offres déjà dans le fichier sont encore en ligne (chacune au plus tous les 3 jours). Celles que leur site a retirées, ou qui affichent « This job is no longer available », sont marquées « expirée » dans la colonne En ligne, grisées et barrées dans Excel, et masquées dans l'application. Elles ne sont pas supprimées : tu gardes la trace de tes candidatures. Cette vérification se décoche dans l'onglet Recherche.

### Le fichier `results/jobs.xlsx`

**Feuille « Offres »** : une ligne par offre, les plus récentes en haut. **Les offres trouvées par la dernière recherche sont surlignées en jaune** ; à la recherche suivante, elles perdent ce surlignage. La case Catégorie a une couleur par catégorie.

| Colonne | Contenu |
|---|---|
| Trouvée le | Date de la recherche qui l'a trouvée |
| Nouvelle | « oui » pour les offres de la dernière recherche (les jaunes), pour les filtrer dans Excel |
| Catégorie | Le type de poste (data, dev…). Pour CareerFinders et EmeraldZebra, si le titre ne correspond à aucun type, c'est leur propre catégorie (« Forex », « FinTech »…). Pour les entreprises suivies, si tu as coché « Garder aussi leurs offres… » : « Entreprises suivies » |
| Score | Les points des compétences citées dans l'offre (1 chacune, ou leur poids) ; recalculé pour toutes les offres à chaque recherche, avec tes poids du moment |
| Titre, Entreprise, Ville | L'offre |
| Zone | Chypre (à Chypre, ou sans lieu sur un site chypriote), États-Unis (« USA only », « Remote - US », get.it), France (« Remote - France », « Paris »), Royaume-Uni (« UK Only », « London »), Andorre (« Andorra la Vella », « Escaldes-Engordany », TreballAndorra, AndorraTools, Turijobs) ou Europe / monde (télétravail ouvert à l'Europe ou à tous : « Europe, EMEA, UK ») |
| Publiée | Date de publication, quand le site la donne |
| Expérience | Ce que l'offre demande : « 2+ ans », « junior » (d'après le titre) ou « non précisé » |
| Contrat, Mode de travail | Temps plein, stage… ; sur place, hybride, télétravail. Vide quand l'offre ne le dit pas |
| Salaire | En brut par mois (un salaire annuel est divisé par 12), quand l'offre l'indique, dans sa monnaie (€, $ ou £) |
| Compétences | Tes compétences trouvées dans l'offre |
| Site, Lien | D'où vient l'offre, avec un lien cliquable |
| Trouvée par | La recherche qui l'a trouvée (« data analyst »…) ou la catégorie du site |
| Statut | Pour toi. L'application ne l'écrit que quand tu choisis un statut dans sa fenêtre |
| Statut modifié le | La date à laquelle tu as choisi ce statut dans l'application |
| Notes | Pour toi, comme Statut |
| En ligne | « oui », « expirée », ou vide tant que l'offre n'a pas été vérifiée |
| Vérifiée le | La dernière fois que l'application a vérifié que l'offre est en ligne |
| Republiée | La date où l'offre avait été vue la première fois, quand elle revient après avoir expiré ou quitté le fichier (`↻` devant son titre dans l'application) |
| Description | Le texte de l'offre, le même que dans l'application |

**Feuille « Résumé »** : le nombre d'offres par catégorie, par site et par statut (ces chiffres suivent tes changements dans Excel), par semaine, et le nombre d'offres expirées.

Le fichier est écrit dans la langue choisie (colonnes, statuts, contrats…). Si tu changes de langue, l'application relit sans problème un fichier écrit dans une autre.

- **Ferme `jobs.xlsx` dans Excel avant de lancer une recherche ou de changer un statut** : Excel bloque le fichier ouvert. L'application te le dit si c'est le cas.
- **Ne supprime pas de lignes pour te débarrasser d'une offre** : mets plutôt « Pas intéressé » dans Statut et filtre.
- **Les offres trouvées il y a plus d'un mois sont retirées automatiquement** à chaque recherche (réglable). Celles qui ont un Statut restent.
- Une offre n'est jamais ajoutée deux fois, même si tu la supprimes ou qu'elle a été retirée. La même offre publiée sur deux sites (même titre, même entreprise) n'est gardée qu'une fois. Si tu utilises aussi Job Application Agent, placé dans un dossier `job_agent` à côté de celui-ci, les offres déjà dans son suivi sont ignorées.
- Pour repartir de zéro, supprime le dossier `results` et le dossier `.cache`.

### Les sauvegardes

Avant chaque recherche, une copie de `jobs.xlsx` est rangée dans `results/backups` (par exemple `jobs_2026-11-23_09-30-00.xlsx`). Les 10 dernières sont gardées ; le nombre se règle dans l'onglet Recherche (0 = pas de copie). Dans le même cadre :
- **Sauvegarder maintenant** fait une copie tout de suite, par exemple avant de modifier le fichier à la main ;
- **Restaurer…** remet une copie à la place de `jobs.xlsx` : le fichier actuel est sauvegardé juste avant, tu peux donc revenir en arrière ;
- **Ouvrir le dossier** montre les copies.

## Les paramètres

Tout se règle dans la fenêtre et s'enregistre dans `settings.json` : bouton « Enregistrer les paramètres » en bas (il apparaît sur les onglets de réglages), `Ctrl+S`, ou au lancement d'une recherche. « Paramètres par défaut… », dans le menu Réglages, remet les réglages d'origine.

**Postes** : un type de poste = une catégorie dans les résultats.
- *Recherches* : ce qui est tapé dans la recherche de chaque site.
- *Mots du titre* : une offre va dans ce type si son titre contient un de ces mots. Une offre qui ne correspond à aucun type est écartée, car les sites renvoient beaucoup d'offres sans rapport avec la recherche. Si un titre correspond à plusieurs types, le premier gagne.
- **+ Ajouter le type Fintech** ajoute un type prêt à l'emploi, en dernier : recherches fintech, payments, compliance, kyc, fraud ; mots du titre paiement, conformité (compliance, KYC, AML), fraude, risk analyst, onboarding, back office, settlement, treasury, crypto, blockchain, forex, trading… Placé en dernier, il ne prend que les titres qu'aucun autre type ne veut (« Payments Developer » reste dans dev). À utiliser avec les fintechs de l'onglet Entreprises. Le bouton disparaît une fois le type ajouté.

**Expérience et villes** :
- *Expérience maximum* : chaque nouvelle offre est lue ; si elle demande plus d'années (« 5+ years of experience », « τουλάχιστον 4 χρόνια »…), elle est écartée. Les titres junior, graduate, trainee, intern sont toujours gardés.
- *Exclure les titres de niveau* : senior, lead, director, head of…
- *Écarter les offres qui exigent* (grec par défaut) : une offre est écartée si elle est écrite en grec ou demande le grec (« Fluent in Greek and English »). Elle est gardée quand le grec est seulement un plus (« Greek is an advantage ») ou qu'il s'agit d'autre chose (« the Greek market »).
- *Villes* : Nicosie, Larnaca, Pyla, Dali, Limassol, avec leurs autres orthographes et leurs quartiers (Strovolos, Ypsonas…). Une offre qui indique seulement « Cyprus » est gardée.
- *Lieux exclus* : une offre qui cite aussi un de ces lieux est en fait à l'étranger (« Limassol, Dubai »). Ne s'applique pas aux entreprises suivies, dont « Limassol ; Yerevan » veut dire « l'un ou l'autre ».
- *Offres publiées depuis moins de* (31 jours) et *Retirer du fichier les offres trouvées il y a plus de* (31 jours, 0 = jamais).
- *Autres mots exclus du titre* : par défaut, les langues autres que le français, l'anglais et le grec.
- *Télétravail : zones acceptées* et *Pages lues par site et par recherche*.

**Autres filtres** :
- *Compétences (Score)* : chaque compétence citée dans l'offre ajoute 1 à son Score, ou son poids écrit après deux-points : `python:3, sql:2, excel`.
- *Mots obligatoires* : l'offre doit en contenir au moins un. *Mots interdits* : l'offre est écartée si elle en contient un (« commission only »…).
- *Entreprises exclues*.
- *Contrats acceptés* et *Modes de travail acceptés*. Une offre qui ne précise rien est toujours gardée.
- *Salaire minimum* (€ brut par mois). Une offre sans salaire indiqué est gardée. Un salaire en dollars ou en livres est comparé après conversion en euros au taux du jour.

**Sites** : les sites sont rangés en colonnes (Chypre, Tech et international, Fintech et finance, Télétravail, États-Unis, Andorre) ; coche ou décoche chacun, et choisis les catégories lues sur CareerFinders. La case « Télétravail réservé aux USA » garde aussi, sur les sites de télétravail, les offres ouvertes seulement aux personnes qui vivent aux États-Unis (« USA only »). Ces offres, comme celles de get.it, demandent presque toujours le droit de travailler aux États-Unis. L'onglet **Informations** explique ce qu'il faut pour travailler pour les États-Unis, même en télétravail (lien dans la colonne États-Unis de l'onglet Sites).

**L'état de santé des sites** s'affiche sous chacun, d'après la dernière recherche, avec ce qu'il faut faire :
- en vert « 120 offres lues · aujourd'hui » ; en gris « aucune offre » (le site a répondu, normal pour un petit site) ou « pas encore lu » ;
- en orange **« a changé : code à corriger »** : le site répond, mais plus comme le code l'attend (une adresse ou une page qui a changé), ou **« aucune offre : code à vérifier »** quand il n'en donne plus alors qu'il en donnait la fois d'avant. Le fichier du dossier `sources` à adapter est indiqué ;
- en rouge **« bloque l'application »** : il refuse maintenant les programmes (HTTP 403, vérification anti-robots de Cloudflare). On ne peut plus le lire : il faut le décocher, il n'y a rien à corriger (contourner un blocage n'est pas permis) ;
- en rouge **« ne répond pas »** : site en panne ou trop lent, sans doute passager, rien à corriger.

En passant la souris, le détail : l'erreur, le fichier à adapter et la date de la dernière lecture réussie. En haut de l'onglet, le compte (« 17 en bon état · 2 à corriger · 1 bloqué(s) · 1 en panne ») : **clique sur un compte** pour voir la liste de ses sites, et sur un site de la liste pour y aller dans l'onglet (sa ligne clignote). Juste en dessous, **un bref résumé nomme les sites qui ne se lisent plus**, par sorte, avec quoi faire (« À corriger : CyprusJobs.com, Jobicy · le site a changé, le code qui le lit est à adapter ») ; un clic sur un nom va aussi au site. Le **titre de l'onglet** dit combien de sites cochés ne se lisent plus (« Sites ⚠ 2 »). À la fin d'une recherche, la ligne d'état de l'onglet Recherche le dit aussi, la notification Windows ajoute « 2 site(s) à vérifier dans l'onglet Sites » (utile pour la recherche automatique), et le journal explique pour chaque site quoi faire. C'est enregistré à chaque recherche dans `.cache/history.json`. Pour vérifier tous les sites tout de suite, sans attendre une recherche, lance les tests en ligne (plus bas).

Dans la colonne Télétravail, les cases **« Télétravail réservé à la France »** et **« Télétravail réservé au Royaume-Uni »** gardent aussi les offres en télétravail ouvertes seulement aux personnes qui vivent dans ce pays (« UK Only », « Remote - France », « London, England ») : sur les sites de télétravail, sur Himalayas et Jobgether (qui cherchent alors aussi dans ces pays) et pour les entreprises suivies dont la case Télétravail est cochée. Leur zone est France ou Royaume-Uni dans Résultats. Ces offres demandent souvent d'y vivre, ou d'y avoir le droit de travailler (au Royaume-Uni, un visa depuis le Brexit ; en France, un employeur demande souvent une adresse et une sécurité sociale françaises) : la fiche de l'offre le signale quand la description le dit. L'onglet **Informations** a une rubrique « Travailler pour la France ou le Royaume-Uni, même en télétravail » (lien sous ces cases) : ce que veut dire l'annonce, le visa britannique depuis le Brexit, le salariat depuis Chypre, le travail en indépendant ou par un « employer of record ». « Ukraine » n'est pas pris pour « UK ».

La colonne **Andorre** ajoute les offres sur place en Andorre : **TreballAndorra** (le portail d'emploi andorran qui permet la lecture par un programme : son robots.txt autorise tout, et l'application lit son flux RSS), **AndorraTools** (qui réunit les offres des portails andorrans ; celles de BuscoFeina et d'Enxampa, qui interdisent les programmes, ne sont jamais ouvertes par l'application : ni description lue, ni vérification en ligne, ni bouton de lecture de la page), **Turijobs** (hôtels et restaurants, sa première page d'offres en Andorre ; l'expérience de sa fiche, « Exp: De 2 a 3 años », est gardée) et **Workable Andorra**. La ville que tu as choisie (à Chypre) ne s'applique pas à ces sites. La case **« Télétravail réservé à l'Andorre »** garde aussi les offres en télétravail ouvertes seulement aux personnes qui vivent en Andorre (Himalayas et Jobgether cherchent alors aussi en Andorre). Leur zone est Andorre dans Résultats. Les offres de TreballAndorra sont en catalan ou en espagnol : l'application connaît les mots de ces langues qui veulent dire la même chose que ceux de tes recherches et de tes types de poste (« comercial » ou « venedor » pour sales, « atenció al client » pour customer support, « informàtic » pour IT, « dades » pour data…), ainsi que leurs contrats (« contracte fixe, jornada completa », « mitja jornada », « contracte temporal »). Les autres portails andorrans ne sont pas lus : BuscoFeina, Enxampa, AndorraWork, La Teva Feina et LaPlaça (« extraction » interdite dans ses mentions légales) l'interdisent dans leurs conditions d'utilisation, InfoJobs bloque les programmes, et le robots.txt du site du Govern (Servei d'Ocupació) l'interdit. L'onglet **Informations** a une rubrique « Travailler en Andorre » (lien dans la colonne Andorre) : le permis de résidence et de travail, les langues, le travail depuis Chypre.

**Entreprises** : les entreprises dont la page carrières est lue. Ça marche pour celles qui recrutent avec Greenhouse, Lever, Workable ou SmartRecruiters (beaucoup d'entreprises fintech, forex et gaming). Pour en ajouter une, ouvre une de ses offres sur son site : si l'adresse contient `greenhouse.io/…`, `jobs.lever.co/…`, `apply.workable.com/…` ou `jobs.smartrecruiters.com/…`, colle ce lien dans le champ en haut et clique sur **Ajouter**. **Tester** dit combien d'offres elle a à Chypre. Coche sa case **Télétravail** pour garder aussi ses offres en télétravail ouvertes à tes zones (« Télétravail : zones acceptées » : « Remote - EMEA », « Europe », « Remote » sans lieu) ou aux États-Unis, en France ou au Royaume-Uni si leur case « Télétravail réservé à… » de l'onglet Sites est cochée ; sinon « Remote (UK) » ou « Remote Poland » sont écartées, car réservées aux personnes qui y vivent. **+ Ajouter les fintechs proposées** ajoute XM, Stripe, Coinbase, Affirm, Mercury, Alpaca, ConsenSys, OKX, Gemini, Payoneer, BitGo, Anchorage Digital et MoonPay, avec Télétravail coché (XM a aussi beaucoup de postes à Chypre). Leurs offres passent par les mêmes filtres que les autres sites ; coche « Garder aussi leurs offres qui ne correspondent à aucun type de poste » pour recevoir tous leurs postes à Chypre (catégorie « Entreprises suivies »).

**Recherche** : notification à la fin, ouverture d'Excel à la fin, vérification des offres expirées, la recherche automatique et les sauvegardes.

**Le menu « ⚙ Réglages »**, en haut à droite, regroupe :
- **Taille du texte** : petit, normal, grand ou très grand. La fenêtre s'élargit si le texte ne tient plus.
- **Lignes du tableau** : compactes (plus d'offres à l'écran), normales ou aérées (plus lisibles).
- **Thème** : clair ou sombre.
- **Langue** : français, anglais ou grec. La fenêtre se rouvre dans la langue choisie, tes réglages sont gardés.
- **Enregistrer les paramètres** (`Ctrl+S`), **Paramètres par défaut…** et **Actualiser les résultats** (`F5`).

Si tu fermes la fenêtre après avoir modifié des paramètres sans les enregistrer, l'application te propose de les enregistrer.

## La recherche automatique

Dans l'onglet **Recherche**, choisis quand elle se lance, puis clique sur **Programmer** :
- **Tous les X jours** (de 1 à 30), par exemple tous les 2 jours ;
- ou **chaque semaine, les jours cochés**, par exemple du lundi au vendredi ;
- **à l'heure et la minute choisies**, par exemple 9:30.

La recherche se lance alors sans ouvrir la fenêtre, avec les derniers paramètres enregistrés. Une notification donne le résultat. L'ordinateur doit être allumé à cette heure-là. **Arrêter** supprime la programmation.

Sous Windows, c'est une tâche « Retrieve Job » du Planificateur de tâches ; sur Mac et Linux, une ligne de `crontab`. Ce qu'une recherche automatique a affiché est dans `.cache/last_run.log`.

## Les tests automatiques

Le dossier `tests` vérifie l'application tout seul. Lance-les depuis le dossier du projet, après avoir ouvert `app.py` une fois :

```
.venv\Scripts\python.exe -m unittest
```

En quelques secondes, ils vérifient :
- la lecture des offres : années d'expérience, langues exigées, contrat, mode de travail, salaire, compétences ;
- les règles de la recherche : villes, doublons, dates, catégories, liens, programmation ;
- le fichier Excel, dans un dossier temporaire (ton vrai fichier n'est jamais touché) : écriture, relecture en français, en anglais et en grec, statuts, notes, sauvegardes, restauration ;
- les zones, les alertes et horaires États-Unis, et la conversion des salaires en dollars et en livres (`test_zones.py`) ; le télétravail pour la France et le Royaume-Uni, Jobgether et les pages sans encodage (`test_france_uk.py`) ; l'Andorre (zone, flux de TreballAndorra, liste d'AndorraTools, page de Turijobs, sites jamais ouverts, mots en catalan et en espagnol, permis de travail) et les parties de l'onglet Informations (`test_andorra.py`) ; l'état de santé des sites et la cause d'une erreur (site changé, bloqué ou en panne), la recherche sans accents avec guillemets et exclusions, et les couleurs des badges (`test_ux.py`) ;
- les traductions : chaque phrase de l'application a sa version anglaise et grecque. Si tu modifies une phrase française dans le code sans mettre à jour `languages/`, le test le signale et indique le fichier ;
- la fenêtre elle-même (`test_window.py`, une trentaine de secondes) : elle s'ouvre sur des offres inventées, dans un dossier temporaire, passe par chaque onglet, survole les graphiques, change de thème et de taille de texte, change un statut et une note puis les annule. Le test échoue si une erreur survient, si une étape bloque la fenêtre plus de 5 secondes, ou si un changement n'arrive pas dans `jobs.xlsx`. La fenêtre apparaît à l'écran pendant ce temps.

Pour vérifier aussi que **chaque site d'emploi répond encore et se lit correctement** (environ 1 minute 30, internet nécessaire) :

```
set RETRIEVE_JOB_ONLINE=1
.venv\Scripts\python.exe -m unittest tests.test_sites_online -v
```

Un site qui a changé sa présentation y apparaît en échec, avec son nom : c'est son fichier dans `sources` qu'il faut adapter.

Sur GitHub, `.github/workflows/tests.yml` lance les tests après chaque envoi de code, et ceux des sites chaque lundi (ou à la demande, onglet *Actions*). GitHub t'envoie un e-mail en cas d'échec. Les serveurs de GitHub peuvent être bloqués par certains sites : un échec de site vu seulement sur GitHub est à revérifier depuis ton PC.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `app.py` | Ouvre la fenêtre et assemble ses onglets |
| `Retrieve Job.pyw` | Le lanceur à double-cliquer sous Windows : ouvre `app.py` sans fenêtre noire |
| `window/` | La fenêtre, un fichier par partie : `results_tab.py`, `stats_view.py`, `settings_tabs.py`, `companies_tab.py`, `search_tab.py`, `info_tab.py`, et `common.py` pour ce qu'ils partagent ; `cell_badges.py` dessine les badges du tableau, `site_health.py` l'état des sites ; `file_worker.py` lit et écrit `jobs.xlsx` en arrière-plan, `watchdog.py` note les blocages et les erreurs |
| `retrieve_jobs.py` | La recherche : interroger les sites, lire les offres, vérifier les anciennes, écrire le fichier |
| `sources/` | Un fichier par groupe de sites |
| `experience.py` | Lecture d'une offre : expérience, langues, contrat, salaire, compétences |
| `zones.py` | La zone d'une offre (Chypre, Europe / monde, États-Unis, France, Royaume-Uni, Andorre), les pays du télétravail, les alertes et les horaires États-Unis |
| `rates.py` | Les taux du dollar et de la livre (Banque centrale européenne), pour comparer les salaires en euros |
| `results_file.py` | Le fichier `jobs.xlsx`, les descriptions et les sauvegardes |
| `settings.py` | Les paramètres et leurs valeurs par défaut |
| `i18n.py`, `languages/` | Les langues : `i18n.py` choisit la langue, `languages/` contient un fichier par langue (`en.py`, `el.py`). Pour en ajouter une, copie `en.py`, traduis-le et ajoute-le dans `i18n.py` : les tests signalent toute phrase oubliée |
| `desktop.py` | Ouvrir un fichier, notifications, recherche automatique |
| `tests/` | Les tests automatiques |

## Créer l'exécutable (.exe)

- **À la main** : ouvre `app.py` une fois (pour l'installation), puis lance `.venv\Scripts\python.exe build_exe.py`. L'application est prête dans `dist\RetrieveJob\` (`RetrieveJob.exe` et son dossier `_internal`, environ 34 Mo), et `dist\RetrieveJob-windows.zip` (16 Mo) est le fichier à mettre dans une *Release* GitHub. Si tu utilises l'application depuis `dist\RetrieveJob`, tes résultats et réglages y sont gardés quand tu la reconstruis ; ils ne vont jamais dans le zip.
- **Automatiquement sur GitHub** : le fichier `.github/workflows/release.yml` construit l'application pour Windows et pour Linux, chacune sur sa propre machine (un système ne peut pas fabriquer le programme d'un autre), vérifie les tests avant, et crée la Release avec `RetrieveJob-windows.zip` et `RetrieveJob-linux.tar.gz` dès que tu publies un numéro de version :
  ```
  git tag v1.0
  git push origin v1.0
  ```

## Bon à savoir

- Si la fenêtre se fige plus de 4 secondes, l'application note dans `.cache/freeze.log` la ligne de code où elle était bloquée et combien de temps cela a duré ; les erreurs de la fenêtre et de ses tâches en arrière-plan vont dans `.cache/errors.log`. Joins ces fichiers si tu signales un problème.
- Rapidité :
  - L'apparence est dessinée par Tk lui-même (thème « clam », aux couleurs de l'application, clair ou sombre, avec ses propres coches) : 3 à 5 fois plus rapide que l'ancien thème Windows 11 (sv_ttk), qui dessinait chaque bouton à partir d'images. Ouvrir ou changer d'onglet prend environ 0,05 s, redimensionner la fenêtre environ 0,1 s.
  - Au démarrage (environ 1 s), les offres viennent d'une copie rapide (`.cache/offers.json`, lue en 0,01 s au lieu de 0,5 s pour `jobs.xlsx`), utilisée tant que `jobs.xlsx` n'a pas changé ; un changement de statut fait dans l'application y est reporté tout de suite. Le module Excel (openpyxl) n'est chargé que si `jobs.xlsx` doit vraiment être lu ou écrit.
  - Changer un statut ou une note ne redessine que les lignes concernées ; l'onglet Statistiques ne redessine ses graphiques que si les offres ou l'apparence ont changé, seulement ceux du sous-onglet affiché, et une seule fois à la fin d'un redimensionnement.
  - L'onglet Informations est un seul bloc de texte, avec son sommaire et son fil d'Ariane.
- **Journal des lenteurs** : chaque moment où la fenêtre est bloquée plus d'une demi-seconde est noté dans `.cache/slow.log`, avec l'onglet affiché et le code en cours (ou « Tk drawing the window » quand c'est le dessin de la fenêtre), ainsi que la durée de chaque démarrage. Le fichier garde ses lignes les plus récentes (200 Ko au plus). Joins-le si l'application te semble lente.
- Changer un statut ou une note s'affiche tout de suite : `jobs.xlsx` est enregistré en arrière-plan, sans bloquer la fenêtre. Le fichier est aussi lu en arrière-plan (au démarrage, avec F5, après une recherche). En quittant, l'application attend que les derniers changements soient enregistrés.
- Les fichiers (`jobs.xlsx`, `settings.json`, les fichiers de `.cache`) sont d'abord écrits à côté, puis mis à la place de l'ancien d'un seul coup : si le PC s'éteint pendant un enregistrement, l'ancien fichier reste intact. Un `settings.json` illisible (modifié à la main, par exemple) est mis de côté dans `settings.broken.json` et l'application repart des paramètres par défaut.
- Dans toutes les langues de l'application (français, anglais, grec), une espace précède ? ! : ; (en grec, « ; » est le point d'interrogation). Elle est insécable, comme celle à l'intérieur des « » : la ponctuation ne se retrouve jamais seule en début de ligne. Un test vérifie qu'aucune phrase, dans aucune langue, ne l'oublie.
- Windows, Mac et Linux : sur Mac, les raccourcis utilisent Cmd (Cmd+S, Cmd+Z) au lieu de Ctrl, dans les menus et l'onglet Informations aussi ; sous Linux, la molette fait défiler les onglets de réglages comme ailleurs. `tests/test_platforms.py` vérifie ces deux points sur n'importe quel système.
- Le nom d'entreprise d'une offre est vidé quand ce n'en est pas un (« $$ », « to $500 ») : une ancienne version du lecteur de Djinni prenait son indicateur de salaire pour l'entreprise. La recherche le fait à chaque fois pour tout le fichier, et le test des sites en ligne vérifie que chaque site donne de vrais noms.
- L'application ne s'ouvre qu'une fois : un double-clic de trop ramène la fenêtre déjà ouverte au premier plan, au lieu d'en ouvrir une seconde qui enregistrerait `jobs.xlsx` en même temps.
- Pour démarrer vite, les onglets de réglages et Statistiques ne sont construits que la première fois que tu les ouvres.
- Si un site ne répond pas, il est sauté et les autres continuent. Si un site ne renvoie plus rien alors qu'il donnait des offres avant, la fin de la recherche le signale : il a sûrement changé sa présentation, et il faudra adapter son code dans le dossier `sources`.
- Une offre dont la page n'a pas pu être lue est gardée avec « page non lue » dans Expérience.
- La lecture de l'expérience, des langues, du contrat et du salaire se base sur le texte de l'offre : elle peut se tromper sur une formulation inhabituelle.
- L'API gratuite de Remotive ne donne plus qu'une dizaine d'offres récentes, donc elle trouve rarement quelque chose. Relocate.me ne laisse lire que ses dernières offres, tous pays confondus : il en trouve peu à Chypre.
- La liste des sites non lus, avec la raison pour chacun, est aussi dans l'onglet Informations (partie Les sites).
- LinkedIn, Indeed, Glassdoor, Careerjet et Jooble ne sont pas inclus : ils bloquent les programmes de ce genre. Arbeitnow non plus (son site et son interface sont derrière la vérification anti-robots de Cloudflare), ni Bazaraki, dont les conditions d'utilisation interdisent la lecture automatique de ses annonces.
- Les liens de **get.it** comptent un clic payé par l'employeur à chaque ouverture : l'application ne les ouvre jamais elle-même (ni pour lire l'offre, ni pour vérifier qu'elle est encore en ligne). Toi seul les ouvres, depuis l'onglet Résultats.
- Pas inclus non plus, car leurs conditions d'utilisation interdisent les robots ou leur site bloque les programmes : ZipRecruiter, Welcome to the Jungle, Dice, Built In, eFinancialCareers, JobToday, The Muse, TotalJobs (Royaume-Uni : robots et extraction interdits par ses conditions), DevelopmentAid (aide au développement : accès limité contre l'extraction automatique), web3.career, ni les portails andorrans BuscoFeina, Enxampa, AndorraWork, La Teva Feina, LaPlaça, InfoJobs et le Servei d'Ocupació du Govern. **USAJOBS** (emplois fédéraux américains) a une interface officielle, mais avec une clé personnelle à demander, et ses offres sont réservées aux citoyens américains.
- **EuroTechJobs** est lu par sa page des offres à Chypre (postes tech : Wargaming, Aylo, Amdocs, Playtech…) ; comme pour Relocate.me, seules les offres qui correspondent à un de tes postes sont gardées.

## Utilisation responsable

Cet outil est fait pour un usage personnel : chercher ses propres offres, une ou quelques fois par jour. Il lit des pages publiques en laissant des pauses entre elles. Respecte les conditions d'utilisation des sites lus, et ne t'en sers pas pour copier leurs offres en masse ou les republier.

## Licence

MIT : voir le fichier [LICENSE](LICENSE).
