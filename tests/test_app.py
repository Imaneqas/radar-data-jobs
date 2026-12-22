from pathlib import Path

import pytest

from radar.anonymisation import anonymize
from radar.chargement import connect, save_success, transform
from radar.collecte.base import CollectionResult

testing = pytest.importorskip("streamlit.testing.v1")
APP = str(Path(__file__).parents[1] / "app" / "streamlit_app.py")


def run_app(monkeypatch, path):
    monkeypatch.setenv("RADAR_DB", str(path))
    app = testing.AppTest.from_file(APP, default_timeout=20).run()
    assert not app.exception
    return app


def test_app_without_data_explains_what_to_do(monkeypatch, tmp_path):
    assert "radar collecte" in run_app(monkeypatch, tmp_path / "absent.duckdb").info[0].value


def build(path, page, engineers, bi):
    offers = {}
    for i in range(engineers + bi):
        engineer = i < engineers
        hit = {**page["hits"][0], "id": str(i)}
        hit["headline"] = "Data Engineer" if engineer else "BI Developer"
        hit["description"] = {"text": "Python and SQL" if engineer else "Power BI and SQL"}
        offers[hit["id"]] = anonymize(hit)
    connection = connect(path)
    save_success(connection, "jobtech", CollectionResult(offers))
    transform(connection)
    connection.close()


def test_small_sample_shows_counts_but_no_comparison(monkeypatch, tmp_path, page):
    build(tmp_path / "radar.duckdb", page, engineers=2, bi=1)
    app = run_app(monkeypatch, tmp_path / "radar.duckdb")
    assert "3 data and AI job ads" in app.markdown[0].value
    reliability, comparison, association = [info.value for info in app.info]
    assert "rough estimates" in reliability
    assert "not compared" in comparison
    assert "not shown" in association
    assert app.dataframe[-1].value["Ads"].tolist() == [2, 1]


def test_each_chart_reads_the_database(monkeypatch, tmp_path, page):
    build(tmp_path / "radar.duckdb", page, engineers=40, bi=30)
    app = run_app(monkeypatch, tmp_path / "radar.duckdb")
    top, by_job, linked, jobs = [table.value for table in app.dataframe]
    assert top["Skill"].tolist() == ["SQL", "Python", "Power BI"]
    assert top["Ads"].tolist() == [70, 40, 30]
    assert list(by_job.columns) == ["Skill", "Data engineer (n = 40)", "BI and analytics (n = 30)"]
    assert linked["Skill"].tolist() == ["Python", "Power BI"]
    assert jobs["Ads"].tolist() == [40, 30]
    app.selectbox[0].select("Power BI").run()
    assert not app.exception
    assert app.dataframe[2].value["Skill"].tolist() == ["SQL"]
