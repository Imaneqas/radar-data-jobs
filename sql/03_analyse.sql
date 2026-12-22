-- Couche analyse : les seules tables lues par l'application. Que des chiffres agrégés, aucun texte d'annonce.
-- Une part est toujours accompagnée du nombre d'offres sur lequel elle est calculée.

CREATE OR REPLACE TEMP VIEW active AS
SELECT offre_id, pays, domaine FROM offre WHERE NOT disparue;

CREATE OR REPLACE TEMP VIEW active_competence AS
SELECT a.offre_id, a.pays, a.domaine, r.libelle AS competence, r.type
FROM active AS a
INNER JOIN offre_competence AS c USING (offre_id)
INNER JOIN ref_competence AS r ON r.competence = c.competence
WHERE c.methode = 'dictionnaire';

-- Vue 1 : que demande le marché ?
CREATE OR REPLACE TABLE analyse_competence AS
WITH total AS (SELECT pays, count(*) AS total FROM active GROUP BY pays)
SELECT c.pays, c.competence, c.type, count(*) AS nb_offres, t.total, count(*) / t.total AS part
FROM active_competence AS c
INNER JOIN total AS t USING (pays)
GROUP BY c.pays, c.competence, c.type, t.total;

-- Vue 2 : qu'est-ce qui change selon le métier ? Seules les familles d'au moins 30 offres sont comparées.
CREATE OR REPLACE TABLE analyse_competence_metier AS
WITH famille AS (
    SELECT pays, domaine, count(*) AS total
    FROM active
    GROUP BY pays, domaine
    HAVING count(*) >= 30
),

compte AS (
    SELECT pays, domaine, competence, count(*) AS nb_offres
    FROM active_competence
    GROUP BY pays, domaine, competence
)

SELECT
    f.pays,
    f.domaine,
    r.libelle AS metier,
    a.competence,
    a.type,
    coalesce(c.nb_offres, 0) AS nb_offres,
    f.total,
    coalesce(c.nb_offres, 0) / f.total AS part
FROM famille AS f
INNER JOIN regle_metier AS r USING (domaine)
INNER JOIN analyse_competence AS a USING (pays)
LEFT JOIN compte AS c USING (pays, domaine, competence);

-- Vue 3 : qu'est-ce qui va ensemble ? Parmi les offres qui citent A (au moins 30), part de celles qui citent B.
CREATE OR REPLACE TABLE analyse_association AS
SELECT
    x.pays,
    x.competence,
    y.competence AS associee,
    count(*) AS nb_offres,
    a.nb_offres AS total,
    count(*) / a.nb_offres AS part,
    b.part AS part_ensemble
FROM active_competence AS x
INNER JOIN active_competence AS y ON y.offre_id = x.offre_id AND y.competence <> x.competence
INNER JOIN analyse_competence AS a ON a.pays = x.pays AND a.competence = x.competence
INNER JOIN analyse_competence AS b ON b.pays = x.pays AND b.competence = y.competence
WHERE a.nb_offres >= 30
GROUP BY x.pays, x.competence, y.competence, a.nb_offres, b.part;

-- Vue 4 : d'où viennent ces chiffres ?
CREATE OR REPLACE TABLE analyse_metier AS
SELECT
    a.pays,
    a.domaine,
    r.libelle AS metier,
    count(*) AS nb_offres,
    count(*) / sum(count(*)) OVER (PARTITION BY a.pays) AS part
FROM active AS a
INNER JOIN regle_metier AS r USING (domaine)
GROUP BY a.pays, a.domaine, r.libelle;

CREATE OR REPLACE TABLE analyse_source AS
SELECT
    source,
    max(date_heure) FILTER (statut = 'succes') AS derniere_reussite,
    arg_max(statut, date_heure) AS dernier_statut,
    arg_max(nb_annonces, date_heure) FILTER (statut = 'succes') AS nb_annonces_lues
FROM brut_collecte
GROUP BY source;
