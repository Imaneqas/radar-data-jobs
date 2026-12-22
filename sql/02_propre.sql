-- Couche propre : une ligne par offre data ou IA, reconstruite en entier depuis la couche brute.
CREATE OR REPLACE TABLE offre AS
WITH vues AS (
    SELECT
        source,
        id_source,
        min(date_collecte) AS vue_premiere_fois,
        max(date_collecte) AS vue_derniere_fois,
        arg_max(contenu, date_collecte) AS contenu
    FROM brut_offre
    GROUP BY source, id_source
),

-- Seule une collecte réussie et complète peut faire disparaître une offre.
derniere_complete AS (
    SELECT source, max(date_heure)::DATE AS jour
    FROM brut_collecte
    WHERE statut = 'succes' AND complete
    GROUP BY source
),

jobtech AS (
    SELECT
        source,
        id_source,
        trim(contenu ->> '$.headline') AS titre,
        trim(contenu ->> '$.employer.name') AS entreprise,
        contenu ->> '$.workplace_address.municipality' AS ville,
        contenu ->> '$.workplace_address.country' AS pays_source,
        (contenu ->> '$.publication_date')::TIMESTAMP::DATE AS date_publication,
        (contenu ->> '$.application_deadline')::TIMESTAMP::DATE AS date_cloture,
        contenu ->> '$.webpage_url' AS url,
        contenu ->> '$.description.text' AS texte,
        vue_premiere_fois,
        vue_derniere_fois
    FROM vues
    WHERE source = 'jobtech'
),

-- La langue se déduit des mots courants : il en faut deux fois plus que dans l'autre langue.
mots AS (
    SELECT
        source,
        id_source,
        len(regexp_extract_all(texte, '(?i)\b(och|att|för|som|med|av|till)\b')) AS sv,
        len(regexp_extract_all(texte, '(?i)\b(and|the|for|with|of|to|you|our)\b')) AS en
    FROM jobtech
),

-- L'ordre 0 est réservé aux exclusions : elles passent avant toutes les familles.
metier AS (
    SELECT
        j.source,
        j.id_source,
        arg_min(coalesce(r.domaine, 'exclu'), r.ordre) AS domaine
    FROM jobtech AS j
    INNER JOIN regle_metier AS r ON regexp_matches(j.titre, '(?i)' || r.motif)
    GROUP BY j.source, j.id_source
)

SELECT
    j.source || ':' || j.id_source AS offre_id,
    j.source,
    j.id_source,
    j.titre,
    j.entreprise,
    j.ville,
    coalesce(p.code, 'inconnu') AS pays,
    CASE WHEN l.sv > 2 * l.en THEN 'sv' WHEN l.en > 2 * l.sv THEN 'en' ELSE 'inconnu' END AS langue,
    j.date_publication,
    j.date_cloture,
    j.vue_premiere_fois,
    j.vue_derniere_fois,
    coalesce(j.vue_derniere_fois < d.jour, false) AS disparue,
    m.domaine,
    j.url
FROM jobtech AS j
INNER JOIN metier AS m USING (source, id_source)
LEFT JOIN mots AS l USING (source, id_source)
LEFT JOIN ref_pays AS p ON lower(p.libelle) = lower(j.pays_source)
LEFT JOIN derniere_complete AS d USING (source)
WHERE m.domaine <> 'exclu';

-- Texte lu par l'extraction des compétences. Il reste en local et n'est jamais publié.
CREATE OR REPLACE TABLE offre_texte AS
SELECT
    o.offre_id,
    o.titre || chr(10) || coalesce(arg_max(b.contenu ->> '$.description.text', b.date_collecte), '')
        AS texte
FROM offre AS o
INNER JOIN brut_offre AS b USING (source, id_source)
GROUP BY o.offre_id, o.titre;
