-- Couche analyse : les tables lues par l'application.

-- Vue « Quels métiers data recrutent en Suède ? »
CREATE OR REPLACE TABLE analyse_metier AS
SELECT
    o.pays,
    o.domaine,
    r.libelle,
    count(*) AS nb_offres,
    count(*) / sum(count(*)) OVER (PARTITION BY o.pays) AS part
FROM offre AS o
INNER JOIN regle_metier AS r USING (domaine)
WHERE NOT o.disparue
GROUP BY o.pays, o.domaine, r.libelle;

-- Fraîcheur et volume de chaque source.
CREATE OR REPLACE TABLE analyse_source AS
SELECT
    source,
    max(date_heure) FILTER (statut = 'succes') AS derniere_reussite,
    arg_max(statut, date_heure) AS dernier_statut,
    arg_max(nb_annonces, date_heure) FILTER (statut = 'succes') AS nb_annonces_lues
FROM brut_collecte
GROUP BY source;
