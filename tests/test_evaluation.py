from collections import Counter
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from radar.anonymisation import anonymize
from radar.chargement import read_config, save_success, transform
from radar.collecte.base import CollectionResult
from radar.extraction import echantillon, evaluation
from radar.extraction.dictionnaire import load_skills

SKILLS = load_skills(read_config("competences"))
PAGE = str(Path(__file__).parents[1] / "outils" / "annoter.py")
TEXTS = {
    "en": "We work with Python and SQL for the team number {0}, and you own topic {0} with care",
    "sv": "Vi arbetar med Python och SQL för grupp {0}, och du äger ämnet {0} med omsorg",
}


def make_ads(count):
    return [
        {
            "offre_id": f"{language}{i}",
            "langue": language,
            "titre": "Data Engineer",
            "entreprise": "Exempel AB",
            "url": "https://example.com",
            "texte": " ".join(TEXTS[language].format(f"{i}{word}") for word in "abc"),
        }
        for language in TEXTS
        for i in range(count)
    ]


def annotate(ads, text="Python, SQL"):
    return [{"offre_id": ad["offre_id"], "competences": text, "termine": "oui"} for ad in ads]


@pytest.fixture
def folder(tmp_path, db, page):
    offers = {}
    for ad in make_ads(4):
        raw = {**page["hits"][0], "id": ad["offre_id"], "headline": ad["titre"]}
        raw["description"] = {**raw["description"], "text": ad["texte"]}
        offers[ad["offre_id"]] = anonymize(raw)
    save_success(db, "jobtech", CollectionResult(offers))
    transform(db)
    echantillon.create(db, tmp_path, per_language=2)
    return tmp_path


def test_language_and_skills_are_stored(folder, db):
    assert db.execute("SELECT langue, count(*) FROM offre GROUP BY 1 ORDER BY 1").fetchall() == [
        ("en", 4),
        ("sv", 4),
    ]
    rows = db.execute("SELECT DISTINCT competence, methode FROM offre_competence").fetchall()
    assert {("Python", "dictionnaire"), ("SQL", "dictionnaire")} <= set(rows)


def test_sample_is_balanced_and_reproducible():
    ads = make_ads(6)
    sample, _ = echantillon.draw(ads, 3)
    assert [ad["langue"] for ad in sample] == ["en", "sv"] * 3
    assert sample == echantillon.draw(list(reversed(ads)), 3)[0]


def test_near_duplicates_are_kept_apart():
    ads = make_ads(2)
    copies = [{**ad, "offre_id": ad["offre_id"] + "-copie"} for ad in ads]
    sample, similar = echantillon.draw(ads + copies, 1)
    chosen = {ad["offre_id"].removesuffix("-copie") for ad in sample}
    assert len(similar) == 2
    assert {name.removesuffix("-copie") for name in similar} == chosen


def test_existing_annotations_are_never_overwritten(folder, db):
    with pytest.raises(FileExistsError):
        echantillon.create(db, folder, per_language=2)


def test_scores_by_hand():
    ad = {"offre_id": "1", "langue": "en", "texte": "Python, SQL and Docker"}
    # Found: Python, SQL, Docker. Expected: Python, SQL, Azure, and DuckDB (not in the dictionary).
    notes = annotate([ad], "python, SQL, Azure, DuckDB")
    score = evaluation.evaluate([ad], notes, SKILLS)["Toutes"]
    assert score.precision == pytest.approx(2 / 3)
    assert score.recall == pytest.approx(2 / 4)
    assert score.recall_in_dictionary == pytest.approx(2 / 3)
    assert score.f1 == pytest.approx(4 / 7)
    assert (dict(score.wrong), dict(score.missed)) == ({"Docker": 1}, {"Azure": 1})
    assert dict(score.unknown) == {"duckdb": 1}


def test_no_score_before_the_end(folder):
    report = folder / "evaluation.md"
    report.write_text(f"a\n{evaluation.START}\nvide\n{evaluation.END}\nb\n", encoding="utf-8")
    with pytest.raises(evaluation.UnfinishedAnnotation):
        evaluation.write_report(folder, report)
    assert "vide" in report.read_text(encoding="utf-8")


def test_report_is_written_between_the_markers(folder):
    rows = echantillon.read_annotations(folder)
    echantillon.write_annotations(
        [{**row, "competences": "Python, SQL", "termine": "oui"} for row in rows], folder
    )
    report = folder / "evaluation.md"
    report.write_text(f"a\n{evaluation.START}\nvide\n{evaluation.END}\nb\n", encoding="utf-8")
    evaluation.write_report(folder, report)
    text = report.read_text(encoding="utf-8")
    assert text.startswith("a\n") and text.endswith("\nb\n") and "vide" not in text
    assert "| Toutes | 4 | 100.0% | 100.0% | 100.0% |" in text


def test_annotation_page_saves_and_moves_on(folder, monkeypatch):
    monkeypatch.setenv("RADAR_ANNOTATION", str(folder))
    app = AppTest.from_file(PAGE, default_timeout=20).run()
    app.text_area[0].input("Python\nDuckDB").run()
    captions = " ".join(caption.value for caption in app.caption)
    assert "Reconnues : Python" in captions and "duckdb" in captions
    assert "SQL" not in captions
    app.button[0].click().run()
    assert not app.exception
    first, second = echantillon.read_annotations(folder)[:2]
    assert (first["competences"], first["termine"]) == ("Python, DuckDB", "oui")
    assert second["termine"] == ""
    assert app.number_input[0].value == 2


def test_only_the_first_ads_are_to_annotate(folder, monkeypatch):
    monkeypatch.setattr(echantillon, "TARGET", 2)
    assert [ad["langue"] for ad in echantillon.read_sample(folder)] == ["en", "sv"]
    assert len(echantillon.read_annotations(folder)) == 4


def test_interval_surrounds_the_measure():
    assert evaluation.interval([(1, 2, 2)] * 10, 1) == "50% à 50%"


def test_precision_is_split_between_tools_and_methods():
    score = evaluation.Score()
    score.add({"Python"}, set(), {"Python", "SQL", "Agile"})
    result = evaluation.precision_by_type(score, Counter(["Python", "SQL", "Agile"]), {"Agile"})
    assert result == {"outils": 0.5, "methodes": 0.0}
