"""Exports the aggregated figures, the only data allowed out of this computer."""

import os
from pathlib import Path

import duckdb

from radar.chargement import ROOT

PUBLIC_DB = ROOT / "publication" / "radar_public.duckdb"

# Every table and column is listed: something new stays private until it is added here.
PUBLIC_TABLES = {
    "analyse_competence": "pays, competence, type, nb_offres, total, part",
    "analyse_competence_metier": (
        "pays, domaine, metier, competence, type, nb_offres, total, part"
    ),
    "analyse_association": "pays, competence, associee, nb_offres, total, part, part_ensemble",
    "analyse_metier": "pays, domaine, metier, nb_offres, part",
    "analyse_source": "source, derniere_reussite, dernier_statut, nb_annonces_lues",
    "analyse_evaluation": ("offres, precision_, rappel, f1, precision_outils, precision_methodes"),
}


class NothingToPublish(Exception):
    pass


def publish(source: Path, target: Path = PUBLIC_DB) -> dict[str, int]:
    """Writes a new file, then swaps it in, so a failure leaves the published one untouched."""
    if not source.exists():
        raise NothingToPublish(f"La base {source} n'existe pas")
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_suffix(".tmp")
    draft.unlink(missing_ok=True)
    counts = {}
    try:
        with duckdb.connect(str(draft)) as public:
            path = str(source).replace("'", "''")
            public.execute(f"ATTACH '{path}' AS private (READ_ONLY)")
            for table, columns in PUBLIC_TABLES.items():
                public.execute(
                    f"CREATE TABLE {table} AS SELECT {columns} FROM private.{table} ORDER BY ALL"
                )
                counts[table] = public.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            public.execute("DETACH private")
        if not counts["analyse_competence"]:
            raise NothingToPublish("Aucune compétence dans la base")
        os.replace(draft, target)
    finally:
        draft.unlink(missing_ok=True)
    return counts
