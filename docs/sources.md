# Sources de données

Pages lues le 22 décembre 2026. Document validé par Imane le même jour ; les décisions listées à la fin restent ouvertes.

Ce document résume des conditions d'utilisation, ce n'est pas un avis juridique.
« Non trouvé » veut dire que l'information n'apparaît pas dans les pages consultées, pas qu'elle n'existe pas.

## Synthèse

| Source | Droit de publier des statistiques | Clé | Statut proposé |
|---|---|---|---|
| JobTech JobSearch (Suède) | Oui, annonces sous CC0 | Aucune | Retenue |
| JobTech Historical Ads (Suède) | Oui, annonces sous CC0 | Aucune pour l'appel testé | Retenue, facultative |
| NAV (Norvège) | Oui, écrit dans les conditions | Jeton | Retenue, après accord d'Imane sur les conditions |
| Greenhouse | Non trouvé | Aucune en lecture | **Décision d'Imane attendue** |
| SmartRecruiters | Non trouvé | Voir plus bas | **Écarter (proposition)** |

## 1. JobTech JobSearch

- **Documentation :** [spécification de l'API](https://jobsearch.api.jobtechdev.se/swagger.json), [guide de démarrage](https://gitlab.com/arbetsformedlingen/job-ads/jobsearch-apis/-/blob/main/docs/GettingStartedJobSearchEN.md), [description des champs](https://gitlab.com/arbetsformedlingen/job-ads/jobsearch/jobsearch-api/-/blob/main/docs/AdFields.md).
- **Licence :** CC0, déclarée dans la spécification officielle (« Ads are licensed under CC0 »). La licence des annonces est donc confirmée à la source.
- **Statistiques :** autorisées. Le [portail de données ouvertes](https://data.jobtechdev.se/) les dit libres d'usage et de partage, quel que soit le but.
- **Limites d'appels :** aucun chiffre trouvé. Le guide prévoit une erreur 429 en cas d'excès. Une page contient 100 offres au plus, la suite se lit avec `offset`.
- **Mention à afficher :** aucune exigée par CC0. Proposition : « Source : Arbetsförmedlingen / JobTech ».
- **Données personnelles :** présentes. `application_contacts` contient nom, e-mail et téléphone, et `employer` a des champs `email` et `phone_number`. Sur 82 offres « data engineer », 23 ont un contact et 25 ont un e-mail **dans le texte de l'annonce**. Retirer les champs ne suffit pas : il faut aussi nettoyer le texte.
- **À savoir :** `country_code` vaut `199` pour la Suède. Ce n'est pas un code ISO.
- **Lien du cahier des charges :** `jobtechdev.se` ne répondait pas ce jour-là (nom de domaine non résolu). Les liens ci-dessus le remplacent.

### Historical Ads

- **Documentation :** [spécification](https://historical.api.jobtechdev.se/swagger.json), CC0 également.
- **Volume :** 4 507 annonces contiennent « data engineer », toutes années confondues.

## 2. NAV Job Vacancy Feed

- **Documentation :** [guide](https://navikt.github.io/pam-stilling-feed/), [conditions](https://arbeidsplassen.nav.no/vilkar-api) (en norvégien).
- **Statistiques :** autorisées. Les conditions permettent de republier les annonces et de les utiliser à des fins statistiques ou analytiques.
- **Conservation :**
  - Une annonce **republiée** doit être retirée dès qu'elle devient inactive et mise à jour dès qu'elle change.
  - Les données personnelles doivent être supprimées dès qu'elles ne sont plus nécessaires.
  - Le guide demande de retirer de son service les annonces inactives et de ne pas exposer leurs contacts.
  - Aucune durée chiffrée trouvée, et rien d'explicite sur l'historique interne d'annonces inactives.
- **Conséquence proposée :** ne publier que des agrégats, ne pas afficher de lien vers une annonce inactive, et vider le texte brut d'une annonce devenue inactive. Question à poser à NAV en cas de doute.
- **Accès :** un jeton public de test existe et change sans préavis. Un jeton privé demande un e-mail à NAV avec identifiant, contact, téléphone et accord écrit sur les conditions. **C'est à Imane de le faire.**
- **Limites d'appels :** aucun chiffre trouvé. L'exemple officiel attend 2 minutes entre deux vérifications du flux.
- **Mention à afficher :** non trouvée. Proposition : « Source : NAV / arbeidsplassen.no ».
- **À savoir :** les annonces de Finn.no sont absentes. Le flux ne se filtre pas par mot-clé, le tri se fait donc chez nous.

## 3. Greenhouse Job Board API

- **Documentation :** [Job Board API](https://developers.greenhouse.io/job-board.html).
- **Accès :** lecture sans clé, seul l'envoi de candidature en demande une.
- **Statistiques :** **non trouvé**. Ni la documentation ni la [page juridique](https://www.greenhouse.com/legal) n'autorisent ou n'interdisent l'usage par un tiers. Le [contrat Greenhouse](https://www.greenhouse.com/master-subscription-agreement) encadre l'API pour ses clients, pas pour nous. La documentation présente l'API comme un moyen, pour une entreprise, de construire sa propre page carrière.
- **Limites d'appels :** possibles, sans chiffre publié.
- **Mention à afficher :** non trouvée.
- **Risque :** les textes d'annonces appartiennent en principe aux entreprises. Publier des agrégats et des liens limite ce risque sans remplacer une autorisation.

## 4. SmartRecruiters Posting API

- **Documentation :** [vue d'ensemble](https://developers.smartrecruiters.com/docs/posting-api), [endpoints](https://developers.smartrecruiters.com/docs/endpoints), [limites](https://developers.smartrecruiters.com/docs/rate-limiting).
- **Usage prévu :** aider les **clients** de SmartRecruiters à construire leur site carrière.
- **Statistiques :** non trouvé. Les [conditions d'utilisation](https://www.smartrecruiters.com/legal/terms-of-use/) visent surtout les candidats et interdisent l'accès automatique aux données d'autres utilisateurs, sans parler de cette API.
- **Signal défavorable :** le [`robots.txt` de l'API](https://api.smartrecruiters.com/robots.txt) interdit tout aux robots, sauf à celui de LinkedIn.
- **Limites d'appels :** 10 requêtes par seconde et 8 simultanées pour la plupart des endpoints.
- **Proposition :** ne pas l'utiliser, même en remplacement.

## Volumes mesurés le 22 décembre 2026

### Suède, JobTech

46 037 offres actives au total. Dix recherches (« data scientist », « data engineer », « data analyst », « dataanalytiker », « dataingenjör », « machine learning engineer », « AI engineer », « analytics engineer », « BI-utvecklare », « business intelligence ») donnent 274 offres distinctes, dont **192 avec un titre data ou IA**.

C'est un ordre de grandeur : le filtre sur le titre est provisoire et les republications n'ont pas été dédoublonnées.

### Norvège, NAV

**Non mesuré.** Même le jeton de test suppose d'accepter les conditions, ce qui revient à Imane. On ne sait donc pas encore si la comparaison Suède-Norvège a un sens.

### Greenhouse

57 identifiants essayés, 30 répondent. Offres dont le lieu cite le pays, puis titres contenant un mot data ou IA :

| Pays | Offres | Titres data ou IA | Seuil de 30 offres |
|---|---|---|---|
| Pays-Bas | 209 | 19 | Non atteint |
| Suède | 57 | 12 | Non atteint |
| Danemark | 53 | 1 | Non atteint |
| Norvège | 30 | 2 | Non atteint |

Ce test n'est pas la liste définitive, prévue à l'étape 2. Il montre que 15 à 25 entreprises Greenhouse ne suffiront sans doute pas pour le Danemark, et que les Pays-Bas sont incertains.

## Décisions attendues d'Imane

1. **Greenhouse :** l'utiliser malgré l'absence de règle écrite (agrégats et liens seulement), écrire à Greenhouse avant, ou s'en passer ?
2. **SmartRecruiters :** confirmer qu'on l'écarte ?
3. **NAV :** lire les conditions et, si elles conviennent, demander un jeton avant l'étape 2.
