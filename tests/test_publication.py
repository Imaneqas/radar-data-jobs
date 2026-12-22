import duckdb
import pytest

from radar.anonymisation import anonymize
from radar.chargement import connect, save_success, transform
from radar.collecte.base import CollectionResult
from radar.publication import PUBLIC_DB, PUBLIC_TABLES, NothingToPublish, publish


@pytest.fixture
def private(tmp_path, page):
    hit = {**page["hits"][0], "headline": "Data Engineer"}
    hit["description"] = {"text": "Phrase confidentielle avec Python et SQL"}
    hit["employer"] = {"name": "Entreprise Secrete AB"}
    path = tmp_path / "radar.duckdb"
    connection = connect(path)
    save_success(connection, "jobtech", CollectionResult({hit["id"]: anonymize(hit)}))
    transform(connection)
    connection.close()
    return path


def columns(path):
    with duckdb.connect(str(path), read_only=True) as connection:
        rows = connection.execute(
            "SELECT table_name, string_agg(column_name, ', ' ORDER BY ordinal_position) "
            "FROM information_schema.columns GROUP BY 1"
        ).fetchall()
    return dict(rows)


def test_public_file_holds_figures_only(private, tmp_path):
    target = tmp_path / "public" / "radar_public.duckdb"
    counts = publish(private, target)
    assert counts["analyse_competence"] == 2
    assert columns(target) == PUBLIC_TABLES
    content = target.read_bytes()
    for secret in (b"confidentielle", b"Secrete", b"90000001"):
        assert secret not in content


def test_failure_keeps_the_published_file(tmp_path):
    target = tmp_path / "radar_public.duckdb"
    target.write_bytes(b"version en ligne")
    empty = tmp_path / "vide.duckdb"
    connection = connect(empty)
    transform(connection)
    connection.close()
    for source in (empty, tmp_path / "absente.duckdb"):
        with pytest.raises(NothingToPublish):
            publish(source, target)
    assert target.read_bytes() == b"version en ligne"
    assert not target.with_suffix(".tmp").exists()


def test_committed_file_matches_the_allowed_columns():
    assert columns(PUBLIC_DB) == PUBLIC_TABLES
