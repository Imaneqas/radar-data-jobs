from datetime import UTC, datetime, timedelta

import httpx
import pytest

from radar.anonymisation import anonymize
from radar.chargement import save_failure, save_success, transform
from radar.cli import collect_all
from radar.collecte import SOURCES, CollectionError
from radar.collecte.base import CollectionResult

DAY_1 = datetime(2027, 1, 1, 8, tzinfo=UTC)
DAY_2 = DAY_1 + timedelta(days=1)
DAY_3 = DAY_1 + timedelta(days=2)


@pytest.fixture
def offers(page):
    return {hit["id"]: anonymize(hit) for hit in page["hits"]}


def gone(db):
    return {row[0] for row in db.execute("SELECT id_source FROM offre WHERE disparue").fetchall()}


def without(offers, offer_id):
    return {key: value for key, value in offers.items() if key != offer_id}


def test_clean_table_keeps_only_data_jobs(db, offers):
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    transform(db)
    rows = db.execute("SELECT id_source, domaine, pays, ville FROM offre ORDER BY 1").fetchall()
    assert rows == [
        ("90000001", "data_engineer", "SE", "Stockholm"),
        ("90000002", "data_analyst", "SE", "Uppsala"),
    ]


def test_two_identical_collections_give_the_same_offers(db, offers):
    for hours in (0, 3):
        save_success(db, "jobtech", CollectionResult(offers), DAY_1 + timedelta(hours=hours))
        transform(db)
        assert db.execute("SELECT count(*) FROM offre").fetchone() == (2,)
        assert db.execute("SELECT count(*) FROM brut_offre").fetchone() == (3,)


def test_missing_offer_is_gone_after_a_complete_collection(db, offers):
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    save_success(db, "jobtech", CollectionResult(without(offers, "90000001")), DAY_2)
    transform(db)
    assert gone(db) == {"90000001"}


def test_offer_seen_again_is_no_longer_gone(db, offers):
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    save_success(db, "jobtech", CollectionResult(without(offers, "90000001")), DAY_2)
    save_success(db, "jobtech", CollectionResult(offers), DAY_3)
    transform(db)
    assert gone(db) == set()
    first, last = db.execute(
        "SELECT vue_premiere_fois, vue_derniere_fois FROM offre WHERE id_source = '90000001'"
    ).fetchone()
    assert (first, last) == (DAY_1.date(), DAY_3.date())


def test_failed_or_incomplete_collection_never_closes_an_offer(db, offers):
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    save_failure(db, "jobtech", "HTTP 500", DAY_2)
    partial = CollectionResult(without(offers, "90000001"), complete=False)
    save_success(db, "jobtech", partial, DAY_3)
    transform(db)
    assert gone(db) == set()


def test_unknown_country_is_not_guessed(db, offers):
    offers["90000001"]["workplace_address"]["country"] = "Atlantis"
    offers["90000002"]["workplace_address"]["country"] = None
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    transform(db)
    assert db.execute("SELECT DISTINCT pays FROM offre").fetchall() == [("inconnu",)]


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Senior Data Scientist", "data_scientist"),
        ("AI & Data Engineer till KomMa Group", "data_engineer"),
        ("Dataingenjör inom Elektromobilitet", "data_engineer"),
        ("Lead Data Analyst", "data_analyst"),
        ("Dataarkitekt", "architecture"),
        ("Machine Learning Engineer - Göteborg", "ingenieur_ia"),
        ("AI-utvecklare till Chalmers", "ingenieur_ia"),
        ("BI-utvecklare inom datalager", "bi"),
        ("AI Product Manager", "autre_ia"),
        ("Doktorand inom maskininlärning", "recherche"),
        ("Doktorand i robotik och artificiell intelligens", "recherche"),
        ("AI Adoption Product Owner, Engineering", "autre_ia"),
        ("Data Center Engineer", None),
        ("Financial Analyst", None),
        ("Biträdande rektor", None),
        ("Mainframe-utvecklare", None),
    ],
)
def test_job_family_comes_from_the_title(db, offers, title, expected):
    offer = {**offers["90000001"], "headline": title}
    save_success(db, "jobtech", CollectionResult({"1": offer}), DAY_1)
    transform(db)
    row = db.execute("SELECT domaine FROM offre").fetchone()
    assert (row[0] if row else None) == expected


def test_no_contact_details_in_any_table(db, offers):
    save_success(db, "jobtech", CollectionResult(offers), DAY_1)
    transform(db)
    for (table,) in db.execute("SELECT table_name FROM duckdb_tables()").fetchall():
        if table == "regle_metier":
            continue
        content = str(db.execute(f"SELECT * FROM {table}").fetchall())
        assert "@" not in content, table
        assert "123 45 67" not in content, table


def test_one_broken_source_does_not_stop_the_others(db, offers, monkeypatch, make_client):
    def broken(queries, client):
        raise CollectionError("panne")

    monkeypatch.setitem(SOURCES, "jobtech", lambda queries, client: CollectionResult(offers))
    monkeypatch.setitem(SOURCES, "autre", broken)
    monkeypatch.setattr("radar.cli.read_config", lambda name: {"jobtech": [], "autre": []})
    client = make_client(lambda request: httpx.Response(500))
    assert collect_all(db, ["autre", "jobtech"], client) == ["autre"]
    statuses = db.execute("SELECT source, statut FROM brut_collecte ORDER BY 1").fetchall()
    assert statuses == [("autre", "echec"), ("jobtech", "succes")]
