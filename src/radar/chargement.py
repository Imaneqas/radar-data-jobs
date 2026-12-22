"""Loads collections into DuckDB and rebuilds the clean and analysis layers."""

import json
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import yaml

from radar.collecte.base import CollectionResult
from radar.extraction.dictionnaire import find_skills, load_skills

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "radar.duckdb"


def read_config(name: str) -> dict:
    return yaml.safe_load((ROOT / "config" / f"{name}.yaml").read_text(encoding="utf-8"))


def run_sql_file(connection: duckdb.DuckDBPyConnection, name: str) -> None:
    connection.execute((ROOT / "sql" / name).read_text(encoding="utf-8"))


def connect(path: Path | str = DEFAULT_DB) -> duckdb.DuckDBPyConnection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(path))
    run_sql_file(connection, "01_brut.sql")
    return connection


def save_success(
    connection: duckdb.DuckDBPyConnection,
    source: str,
    result: CollectionResult,
    now: datetime | None = None,
) -> None:
    """The ads and the run are written together, or not at all."""
    now = now or datetime.now(UTC)
    rows = [
        (source, offer_id, now.date(), json.dumps(raw, ensure_ascii=False))
        for offer_id, raw in result.offers.items()
    ]
    connection.begin()
    try:
        if rows:
            connection.executemany("INSERT OR REPLACE INTO brut_offre VALUES (?, ?, ?, ?)", rows)
        connection.execute(
            "INSERT INTO brut_collecte VALUES (?, ?, 'succes', ?, ?, NULL)",
            [source, now.replace(tzinfo=None), result.complete, len(rows)],
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def save_failure(
    connection: duckdb.DuckDBPyConnection, source: str, message: str, now: datetime | None = None
) -> None:
    now = now or datetime.now(UTC)
    connection.execute(
        "INSERT INTO brut_collecte VALUES (?, ?, 'echec', false, 0, ?)",
        [source, now.replace(tzinfo=None), message],
    )


def extract_skills(connection: duckdb.DuckDBPyConnection) -> None:
    skills = load_skills(read_config("competences"))
    rows = [
        (offer_id, name, "dictionnaire", excerpt)
        for offer_id, text in connection.execute("SELECT * FROM offre_texte").fetchall()
        for name, excerpt in find_skills(text, skills).items()
    ]
    connection.execute(
        "CREATE OR REPLACE TABLE offre_competence "
        "(offre_id VARCHAR, competence VARCHAR, methode VARCHAR, extrait VARCHAR)"
    )
    if rows:
        connection.executemany("INSERT INTO offre_competence VALUES (?, ?, ?, ?)", rows)


def transform(connection: duckdb.DuckDBPyConnection) -> None:
    """Rebuilds everything after the raw layer, so a rule change applies to past data."""
    jobs = read_config("metiers")
    rules = [(0, None, None, pattern) for pattern in jobs["exclusions"]]
    rules += [
        (rank, family["id"], family["libelle"], family["motif"])
        for rank, family in enumerate(jobs["familles"], start=1)
    ]
    connection.begin()
    try:
        connection.execute(
            "CREATE OR REPLACE TABLE regle_metier "
            "(ordre INTEGER, domaine VARCHAR, libelle VARCHAR, motif VARCHAR)"
        )
        connection.executemany("INSERT INTO regle_metier VALUES (?, ?, ?, ?)", rules)
        connection.execute("CREATE OR REPLACE TABLE ref_pays (libelle VARCHAR, code VARCHAR)")
        connection.executemany(
            "INSERT INTO ref_pays VALUES (?, ?)", list(read_config("pays").items())
        )
        run_sql_file(connection, "02_propre.sql")
        extract_skills(connection)
        run_sql_file(connection, "03_analyse.sql")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
