import json

import pytest

from radar.chargement import (
    dictionary_fingerprint,
    load_evaluation,
    load_labels,
    read_config,
    run_sql_file,
)


@pytest.fixture
def market(db):
    """30 data engineers and 29 BI offers in Sweden, plus one offer that disappeared."""
    load_labels(db, read_config("libelles_en"))
    db.execute("CREATE TABLE regle_metier (ordre INTEGER, domaine VARCHAR, libelle VARCHAR)")
    db.execute("INSERT INTO regle_metier VALUES (1, 'data_engineer', 'DE'), (2, 'bi', 'BI')")
    db.execute(
        "CREATE TABLE offre AS SELECT 'o' || i AS offre_id, 'SE' AS pays, "
        "if(i < 30, 'data_engineer', 'bi') AS domaine, i = 59 AS disparue FROM range(60) t(i)"
    )
    db.execute(
        "CREATE TABLE offre_competence AS "
        "SELECT 'o' || i AS offre_id, 'Python' AS competence, 'dictionnaire' AS methode "
        "FROM range(60) t(i) WHERE i < 30 OR i = 59 "
        "UNION ALL SELECT 'o' || i, 'Qualité des données', 'dictionnaire' FROM range(15, 44) t(i)"
    )
    run_sql_file(db, "03_analyse.sql")
    return db


def test_share_is_counted_on_active_offers(market):
    rows = market.execute(
        "SELECT competence, type, nb_offres, total, part FROM analyse_competence ORDER BY 1"
    ).fetchall()
    assert rows == [
        ("Data quality", "method", 29, 59, pytest.approx(29 / 59)),
        ("Python", "tool", 30, 59, pytest.approx(30 / 59)),
    ]


def test_job_family_under_30_offers_is_not_compared(market):
    rows = market.execute(
        "SELECT domaine, competence, nb_offres, part FROM analyse_competence_metier ORDER BY 2"
    ).fetchall()
    assert rows == [("data_engineer", "Data quality", 15, 0.5), ("data_engineer", "Python", 30, 1)]


def test_association_needs_30_offers_and_uses_them_as_total(market):
    rows = market.execute(
        "SELECT competence, associee, nb_offres, total, part, part_ensemble "
        "FROM analyse_association"
    ).fetchall()
    assert rows == [("Python", "Data quality", 15, 30, 0.5, pytest.approx(29 / 59))]


def test_labels_only_name_existing_entries():
    labels = read_config("libelles_en")
    skills = {
        name for group in read_config("competences")["competences"].values() for name in group
    }
    assert set(labels["competences"]) <= skills
    assert set(labels["methodes"]) <= skills
    assert set(labels["metiers"]) == {f["id"] for f in read_config("metiers")["familles"]}


def test_two_skills_never_share_a_label(db):
    load_labels(db, read_config("libelles_en"))
    total, distinct = db.execute(
        "SELECT count(*), count(DISTINCT libelle) FROM ref_competence"
    ).fetchone()
    assert total == distinct


@pytest.mark.parametrize(("same_dictionary", "expected"), [(True, 1), (False, 0)])
def test_score_of_another_dictionary_is_not_loaded(db, tmp_path, same_dictionary, expected):
    path = tmp_path / "evaluation.json"
    score = {"offres": 30, "precision": 0.6, "rappel": 0.8, "f1": 0.7}
    score |= {"precision_outils": 0.9, "precision_methodes": 0.3}
    score["dictionnaire"] = dictionary_fingerprint() if same_dictionary else "autre"
    path.write_text(json.dumps(score), encoding="utf-8")
    load_evaluation(db, path)
    assert db.execute("SELECT count(*) FROM analyse_evaluation").fetchone()[0] == expected
