# Décisions

Chaque entrée répond à la question : « pourquoi ce choix ? »

## Étape 0 : cadrage (22 décembre 2026)

### La racine du projet est le dossier `Cap_VIE`

Les documents de travail y étaient déjà. Un sous-dossier n'aurait rien apporté. Le dépôt GitHub pourra s'appeler `radar-data-jobs`, son nom ne dépend pas de celui du dossier.

### `uv` gère Python et les dépendances

`uv` installe la version de Python écrite dans `.python-version` (3.13) et fige les versions exactes dans `uv.lock`. Une autre personne obtient donc le même environnement avec `uv sync`. Le Python 3.10 déjà présent sur l'ordinateur n'est pas touché.

### Le code est dans `src/radar`

Avec un dossier `src/`, les tests utilisent le paquet installé et non le dossier courant. Une erreur d'installation se voit donc dans les tests, pas chez l'utilisateur.

### Seulement `pytest` et `ruff` pour l'instant

`httpx`, `pydantic`, `duckdb` et `streamlit` seront ajoutés à l'étape qui en a besoin. Chaque dépendance du projet a ainsi un usage visible.

### `data/` et `.env` sont exclus avant le premier commit

Un fichier supprimé reste dans l'historique Git. L'exclure dès le départ évite d'avoir à réécrire cet historique.

### Les droits sont vérifiés avant de coder

JobTech (CC0) et NAV (usage statistique autorisé) sont clairs. Greenhouse et SmartRecruiters n'ont pas de règle trouvée pour notre usage. Détails et décisions à prendre : [sources.md](sources.md).

### Les données personnelles sont aussi dans le texte des annonces

Sur 82 offres JobTech, 25 ont un e-mail dans la description. À l'étape 1, il faudra nettoyer le texte et pas seulement retirer les champs de contact.

## Étape 1 : de bout en bout (22 décembre 2026)

Validée par Imane le 22 décembre 2026.

### Des recherches ciblées plutôt que toutes les annonces

La Suède compte environ 46 000 offres actives. On envoie 17 recherches (`config/recherches.yaml`) et on garde les titres data ou IA. C'est rapide et respectueux de l'API. En échange, une offre au titre inhabituel peut manquer.

### Les titres sont triés par des règles, dans un ordre fixe

`config/metiers.yaml` contient une expression régulière par famille, et la première qui correspond gagne. « Data Scientist / AI Engineer » est donc compté une seule fois, en data scientist. Une règle se lit et se corrige facilement, mais elle ignore le contenu de l'annonce : « Business Controller inom AI » entre dans « Autres métiers de l'IA ». Ces règles ont été relues sur les vrais titres, pas évaluées par un score.

### La couche brute garde une ligne par offre et par jour

La clé (source, identifiant, jour) remplace la ligne si on relance le même jour, donc aucun doublon. Les dates de première et de dernière vue se calculent ensuite en SQL.

### Les couches propre et analyse sont reconstruites à chaque fois

Une règle corrigée s'applique ainsi à tout l'historique avec `radar transforme`, sans appel réseau. Au volume actuel, cela prend quelques secondes.

### Une offre disparaît seulement après une collecte réussie et complète

La disparition se déduit des dates : l'offre n'a pas été vue depuis la dernière collecte complète. Un échec n'écrit aucune offre, et une collecte incomplète n'est pas prise comme référence. Limite : retirer un terme de recherche ferait passer pour disparues les offres trouvées par lui seul.

### L'anonymisation a lieu avant l'écriture

Trois actions : supprimer les champs de contact, masquer e-mails et téléphones partout, masquer dans le texte les noms listés comme contacts. Limite : un nom écrit dans l'annonce sans figurer dans les contacts reste présent. C'est une raison de plus de ne jamais publier le texte.

### `pydantic` contrôle seulement les champs utilisés

Si JobTech renomme `headline`, la collecte s'arrête avec une erreur au lieu d'écrire des titres vides. Un nouveau champ dont on ne se sert pas ne bloque rien.

### La première vue montre les métiers, pas les compétences

Le dictionnaire de compétences arrive à l'étape 3, avec son évaluation. Montrer des compétences avant donnerait des chiffres non vérifiés.

### Contrôles effectués

- 655 annonces lues, 303 gardées après correction des règles. Deux collectes le même jour donnent le même nombre.
- 10 offres tirées au hasard : titre, entreprise, ville et dates identiques à la fiche renvoyée par l'API.
- Aucun « @ » ni champ de contact dans la base.

### Limites connues

- 12 annonces répètent la même entreprise, le même titre et la même ville. Elles sont comptées : on ne sait pas encore si ce sont des republications ou des postes distincts. À traiter avec les doublons de l'étape 2.
- `langue` est vide : JobTech ne donne pas la langue de l'annonce.

## Étape 3 : compétences (22 décembre 2026)

Validée par Imane le 22 décembre 2026.

L'étape 3 passe avant l'étape 2, avec la Suède seule, car Greenhouse et NAV attendent encore une décision.

### L'échantillon est tiré avant d'écrire le dictionnaire

Un dictionnaire testé sur les textes qui ont servi à l'écrire aurait un score trop flatteur. Les 100 offres à annoter ont donc été isolées d'abord. Les 32 annonces presque identiques à elles (au moins la moitié des suites de 5 mots en commun) ont aussi été écartées.

### 50 offres par langue

La Suède a plus d'offres en suédois, mais un partage égal mesure aussi bien le dictionnaire dans les deux langues. Le score global décrit donc l'échantillon, pas le marché.

### La langue vient des mots courants

On compte « och », « att », « för » contre « and », « the », « for » en SQL. Sans dépendance ni modèle, cela classe 300 offres sur 303. Les 3 autres restent « inconnu ».

### Des mots simples par défaut, des motifs pour les pièges

La plupart des compétences sont des variantes en mot entier. `R`, `C`, `Go`, `Julia` et `SAS` ne comptent que dans un contexte précis, par exemple à côté d'un autre langage. En échange, un « R » isolé sera manqué : on préfère rater quelques cas que compter « R&D ».

### Chaque compétence garde son extrait

`offre_competence.extrait` contient la phrase qui justifie la détection. On peut donc vérifier un résultat sans relire l'annonce. Cette colonne reste locale.

### GDPR n'est pas dans le dictionnaire

Beaucoup d'annonces parlent du GDPR pour le traitement des candidatures. Le compter comme compétence serait trompeur.

### Une page d'annotation plutôt qu'un tableur

La moitié des annonces dépasse 600 mots, illisibles dans une cellule. `outils/annoter.py` affiche le texte et enregistre dans un CSV. Elle ne montre jamais ce que le dictionnaire trouve dans l'offre, pour ne pas influencer la référence.

### Le rappel compte les compétences absentes du dictionnaire

Ne mesurer que les 95 compétences suivies cacherait les oublis. Un second rappel, limité au dictionnaire, montre si l'erreur vient d'une compétence absente ou d'une variante manquée.

### Le guide a été précisé après 10 offres, pas le dictionnaire

Les 10 premières annotations ont montré des cas flous : mots trop généraux, méthodes oubliées, synonymes. Trois règles ont été ajoutées au guide avec l'accord d'Imane, et ces 10 offres sont reprises. Le dictionnaire n'a pas changé : le corriger à ce moment fausserait le score.

### 30 offres annotées au lieu de 100

Annoter 100 longues offres demandait trop de temps. L'ordre du tirage étant aléatoire, les 30 premières restent un échantillon valable. On y perd en précision : le score est un ordre de grandeur, et les langues ne se comparent plus. Le choix a été fait avant de voir un score, sinon on aurait pu s'arrêter au moment le plus flatteur.

### Seul le score à l'aveugle est publié

Précision 64 %, rappel 86 %, F1 74 % sur 30 offres. L'annotation oublie des compétences pourtant écrites, donc la précision est sous-estimée. Une relecture des écarts a donné « oui » 107 fois sur 107, soit 100 % de précision. Imane a choisi de l'écarter et de garder un score plus bas, mais obtenu sans voir les réponses du dictionnaire.

### Le dictionnaire n'est pas corrigé après le score

On connaît certaines de ses erreurs (diplômes, noms de services, SSAS). Les corriger maintenant donnerait une version sans score valable. Il faudrait annoter de nouvelles offres de la réserve.

## Étape 4 : application (23 décembre 2026)

Partie locale validée par Imane le 23 décembre 2026. La mise en ligne reste à faire.

### La question porte sur la Suède

Une seule source est branchée. Le titre annonce donc la Suède, et la comparaison entre pays devient une comparaison entre métiers. Elle pourra revenir si la Norvège est ajoutée.

### Le seuil de 30 offres est écrit en SQL

Une famille de métier ou une compétence sous 30 offres n'entre pas dans les tables de comparaison. L'application ne peut donc pas l'afficher par erreur. Trois familles passent le seuil : data engineer, ingénierie IA et BI.

### L'application lit seulement des tables agrégées

Tous les calculs sont dans `sql/03_analyse.sql`. Chaque chiffre affiché se retrouve avec une requête, et aucun texte d'annonce n'arrive dans la page.

### Outils et méthodes sont distingués

La précision mesurée est de 88 % sur les outils et de 27 % sur les méthodes. Un score moyen cacherait cet écart. L'application sépare donc les deux par la couleur et donne l'avertissement avant le premier graphique. Le découpage a été fait après le calcul du score, mais il ne change ni le dictionnaire ni le score global.

### Les associations sont comparées à l'ensemble des offres

SQL apparaît dans 55 % des offres qui citent Python, mais aussi dans 45 % de toutes les offres. Sans ce repère, on prendrait une compétence simplement fréquente pour une vraie association.

### Les noms anglais sont dans un fichier à part

`config/competences.yaml` est figé depuis l'évaluation. `config/libelles_en.yaml` traduit les noms à l'affichage sans toucher au dictionnaire ni à son empreinte.

### Un score ne s'affiche que pour son dictionnaire

`docs/evaluation.json` garde l'empreinte du dictionnaire évalué. Si le dictionnaire change, l'application retire le score au lieu d'afficher un chiffre périmé.

### Des graphiques ECharts plutôt qu'Altair

Streamlit 1.69 les recommande et les intègre déjà, donc sans nouvelle dépendance. Ils suivent le thème clair ou sombre.

### La version publique lit un fichier à part

`radar publie` copie six tables de chiffres dans `publication/radar_public.duckdb`. Les tables et les colonnes autorisées sont écrites une par une : une nouvelle donnée reste privée tant qu'on ne l'ajoute pas. La base complète contient le texte des annonces et ne quitte pas l'ordinateur.

### L'application locale lit le même fichier que la version en ligne

On voit ainsi exactement ce que verra un visiteur. En échange, il faut lancer `radar publie` après une collecte.
