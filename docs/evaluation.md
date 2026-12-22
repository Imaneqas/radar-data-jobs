# Évaluation de l'extraction des compétences

## Résultats

<!-- scores : début -->
Mesuré le 23/12/2026, dictionnaire `9ce7d992991e`.

| Offres | Nombre | Précision | Rappel | F1 | Rappel hors compétences absentes |
|---|---|---|---|---|---|
| Toutes | 30 | 64.3% | 85.8% | 73.5% | 99.5% |
| Anglais | 15 | 70.6% | 82.2% | 75.9% | 100.0% |
| Suédois | 15 | 56.2% | 92.4% | 69.9% | 98.6% |

- **Intervalle à 95 % :** précision 58% à 71%, rappel 79% à 93%
- **Trouvées à tort le plus souvent :** Machine learning (11), Visualisation et tableaux de bord (8), Qualité des données (7), Pipelines de données (7), Agile et Scrum (6), Gouvernance des données (5), CI/CD (5), Modélisation des données (5), MLOps (4), Entrepôt de données (4)
- **Manquées le plus souvent :** C (1)
- **Absentes du dictionnaire :** splunk (2), dynatrace (2), react (2), foundry (1), data integration (1), argocd (1), streamlit (1), jenkins (1), beam (1), tekton (1)
- **Précision par type :** 88.5% sur les outils et langages, 27.1% sur les méthodes et notions
<!-- scores : fin -->

## Comment lire ce score

**La précision ne mesure pas seulement les erreurs du dictionnaire.** Beaucoup de compétences comptées « à tort » sont écrites dans l'annonce mais absentes de l'annotation. Exemples : PostgreSQL et pandas dans l'offre 7, Python dans l'offre 13, Kubernetes dans l'offre 14.

De vraies erreurs du dictionnaire existent aussi :

- « MSc in Machine Learning, Computer Science, Statistics » compte un diplôme comme deux compétences (offre 25) ;
- « enheten för Datastyrning », le nom d'un service, compte comme gouvernance des données (offre 14) ;
- « SQL Server Analysis Services » compte SQL Server en plus de SSAS (offre 6).

**Le score cache deux situations très différentes.** Les outils (Python, Azure) sont bien confirmés par l'annotation, les méthodes (qualité des données, CI/CD) beaucoup moins. Pour les méthodes, on ne sait pas séparer les oublis de l'annotation et les erreurs du dictionnaire. L'application le signale en haut de page.

**Le rappel limité au dictionnaire est sans doute optimiste.** Une compétence oubliée à la fois par l'annotation et par le dictionnaire reste invisible.

**Seul ce score est retenu.** Une relecture des 107 écarts a été essayée pour séparer les oublis de l'annotation et les erreurs du dictionnaire. Toutes les réponses étaient « oui », y compris pour des cas que le guide exclut : elle donnait 100 % de précision, un résultat non crédible. Elle a été écartée. La précision réelle est donc sans doute supérieure à 64 %, sans qu'on puisse dire de combien.

## Méthode

- **Échantillon :** 100 offres tirées au hasard le 22 décembre 2026 (graine 2026), 50 en anglais et 50 en suédois, dans un ordre aléatoire qui alterne les langues. Deux annonces presque identiques ne sont pas tirées ensemble. **Les 30 premières sont annotées**, soit 15 par langue.
- **Séparation :** le dictionnaire a été écrit en lisant 171 autres offres. 32 annonces trop proches de l'échantillon ont aussi été écartées de cette lecture.
- **Objectif réduit de 100 à 30 offres :** décidé par Imane le 22 décembre 2026 après 10 annotations, pour limiter le temps de travail et avant tout calcul de score. Les 70 autres restent en réserve et n'ont pas servi à écrire le dictionnaire.
- **Référence :** annotation manuelle d'Imane, selon le [guide](guide_annotation.md), sans voir les résultats du dictionnaire. Dans les 10 premières offres, Claude Code a corrigé la forme (virgules, une faute de frappe, mots trop généraux, un synonyme) selon le guide, avec l'accord d'Imane et sans ajouter de compétence. Avant le calcul, cinq autres saisies ont été corrigées avec son accord dans les offres 13, 18, 19 et 28 (coquilles et mots mal traduits, dont une interprétation : « Data Records » lu comme « entrepôt de données »).
- **Dictionnaire figé avant l'annotation :** empreinte `9ce7d992991e`. Si l'empreinte affichée avec les scores est différente, le dictionnaire a changé entre-temps.

## Lire les scores

- **Précision :** parmi les compétences trouvées, part de celles qui sont justes.
- **Rappel :** parmi les compétences notées par Imane, part de celles qui sont trouvées. Une compétence absente du dictionnaire compte comme manquée.
- **F1 :** moyenne harmonique des deux. Elle est basse dès que l'une des deux est basse.

## Limites

- Une seule personne annote : l'accord entre deux annotateurs n'est pas mesuré.
- 30 offres donnent un ordre de grandeur. Avec 15 offres par langue, l'anglais et le suédois ne peuvent pas être comparés sérieusement.
- Le marché suédois réel n'est pas à 50/50 entre langues. Le score « Toutes » décrit l'échantillon.
- 3 offres dont la langue n'est pas claire n'ont pas pu être tirées.
- Corriger le dictionnaire d'après les erreurs de cet échantillon rendrait un second score trop flatteur. Il faudrait alors annoter de nouvelles offres, par exemple dans la réserve.
