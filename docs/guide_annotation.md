# Guide d'annotation

Objectif : noter à la main les compétences techniques de 30 offres, pour mesurer si le dictionnaire les trouve.

## Lancer la page

```powershell
uv run streamlit run outils/annoter.py
```

Chaque clic sur « Enregistrer » sauvegarde dans `data/annotation/annotations.csv`. On peut fermer et reprendre plus tard.

## La règle

**Noter chaque compétence technique que l'annonce demande, apprécie ou utilise dans le poste.** Langage, outil, plateforme, cloud ou méthode.

| Cas | Que faire |
|---|---|
| « Meriterande », « nice to have », « a plus » | Noter |
| Outil déjà utilisé par l'équipe | Noter |
| Compétence absente de la liste du projet | Noter quand même, avec les mots de l'annonce |
| Compétence citée plusieurs fois | Noter une seule fois |
| Exemple « Power BI, Tableau ou liknande » | Noter Power BI et Tableau |
| Domaine d'un diplôme (« degree in statistics ») | Ne pas noter |
| Client ou entreprise citée (SAS, la compagnie aérienne) | Ne pas noter |
| Mot trop général, sans outil ni méthode précise : « AI », « BI », « cloud », « databases », « relational databases » | Ne pas noter |
| Qualité humaine, langue parlée, permis | Ne pas noter |

**Noter aussi les méthodes, pas seulement les outils :** machine learning, qualité des données, CI/CD, agile. Elles se voient moins qu'un nom de logiciel.

**Si un terme s'affiche « Hors liste »,** chercher la même idée dans « Compétences suivies par le projet ». Si elle y est, utiliser ce nom : « star models » devient « Modélisation des données ». Sinon, garder le mot de l'annonce.

**Séparer chaque compétence par une virgule :** « QlikView, QlikSense », pas « QlikView/QlikSense ».

**Ne rien déduire.** PyTorch écrit sans « deep learning » donne seulement PyTorch.

## Pour que l'évaluation reste honnête

- Ne pas ouvrir la table `offre_competence` ni `config/competences.yaml` avant d'avoir fini.
- Un traducteur est permis pour le suédois. Ne pas demander à une IA de relever les compétences.
- En cas de doute, choisir, puis garder le même choix jusqu'à la fin.

## Commencer par 10 offres

Les 10 premières ont servi à tester ce guide. Les règles sur les mots trop généraux, les méthodes et les termes « Hors liste » ont été ajoutées ensuite, le 22 décembre 2026. Ces 10 offres sont donc à reprendre avant de continuer.
