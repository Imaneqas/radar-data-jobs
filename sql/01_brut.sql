-- Couche brute : la réponse de l'API sans les coordonnées de personnes, une ligne par offre et par jour.
CREATE TABLE IF NOT EXISTS brut_offre (
    source VARCHAR NOT NULL,
    id_source VARCHAR NOT NULL,
    date_collecte DATE NOT NULL,
    contenu JSON NOT NULL,
    PRIMARY KEY (source, id_source, date_collecte)
);

-- Journal des collectes, échecs compris. Dates en UTC.
CREATE TABLE IF NOT EXISTS brut_collecte (
    source VARCHAR NOT NULL,
    date_heure TIMESTAMP NOT NULL,
    statut VARCHAR NOT NULL,
    complete BOOLEAN NOT NULL,
    nb_annonces INTEGER NOT NULL,
    erreur VARCHAR
);
