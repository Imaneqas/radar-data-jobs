from pathlib import Path

import pytest

from radar.anonymisation import anonymize
from radar.chargement import connect, save_success, transform
from radar.collecte.base import CollectionResult

testing = pytest.importorskip("streamlit.testing.v1")
APP = str(Path(__file__).parents[1] / "app" / "accueil.py")


def run_app(monkeypatch, path):
    monkeypatch.setenv("RADAR_DB", str(path))
    app = testing.AppTest.from_file(APP, default_timeout=20).run()
    assert not app.exception
    return app


def test_app_without_data_explains_what_to_do(monkeypatch, tmp_path):
    assert "radar collecte" in run_app(monkeypatch, tmp_path / "absent.duckdb").info[0].value


def test_app_shows_the_figures_of_the_database(monkeypatch, tmp_path, page):
    path = tmp_path / "radar.duckdb"
    connection = connect(path)
    offers = {hit["id"]: anonymize(hit) for hit in page["hits"]}
    save_success(connection, "jobtech", CollectionResult(offers))
    transform(connection)
    connection.close()
    app = run_app(monkeypatch, path)
    assert "1 annonces sur 2 (50%)" in app.markdown[0].value
    assert app.dataframe[0].value["nb_offres"].tolist() == [1, 1]
