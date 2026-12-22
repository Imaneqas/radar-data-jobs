import pytest

from radar.chargement import read_config
from radar.extraction.dictionnaire import find_skills, load_skills, recognize

SKILLS = load_skills(read_config("competences"))


@pytest.mark.parametrize(
    ("text", "skill"),
    [
        ("Erfarenhet av Python, SQL och R", "R"),
        ("Python/R", "R"),
        ("programmering i R.", "R"),
        ("languages such as Go, Java or Scala", "Go"),
        ("C/C++ and Linux", "C"),
        ("C/C++ and Linux", "C++"),
        ("C# och .NET", "C#"),
        ("C# och .NET", ".NET"),
        ("build Spark pipelines", "Spark"),
        ("PySpark", "Spark"),
        ("Goda kunskaper i Excel", "Excel"),
        ("Word, PowerPoint och excel", "Excel"),
        ("SQL, SAS eller R", "SAS"),
        ("Power BI- och Fabric-konsult", "Microsoft Fabric"),
        ("Azure SQL Server", "SQL Server"),
        ("CI/CD", "CI/CD"),
        ("scikit-learn", "scikit-learn"),
        ("maskininlärningsmodeller", "Machine learning"),
        ("en datamodellerare", "Modélisation des données"),
    ],
)
def test_skill_is_found(text, skill):
    assert skill in find_skills(text, SKILLS)


@pytest.mark.parametrize(
    ("text", "skill"),
    [
        ("You excel at your job", "Excel"),
        ("Excel at your job", "Excel"),
        ("Operational excellence", "Excel"),
        ("Our R&D team", "R"),
        ("R & D", "R"),
        ("HR and Finance", "R"),
        ("Ready? Go for it", "Go"),
        ("the go-to person", "Go"),
        ("C:a 5000 studenter", "C"),
        ("C# and Java", "C"),
        ("Python, C++", "C"),
        ("Spark your curiosity", "Spark"),
        ("we spark ideas", "Spark"),
        ("företag som DICE, Spotify, SEB och SAS", "SAS"),
        ("a data fabric strategy", "Microsoft Fabric"),
        ("JavaScript", "Java"),
        ("Microsoft SQL Server", "SQL"),
        ("NoSQL", "SQL"),
        ("digital", "Git"),
        ("html", "Machine learning"),
    ],
)
def test_trap_is_avoided(text, skill):
    assert skill not in find_skills(text, SKILLS)


def test_excerpt_shows_the_reason():
    assert "med Python" in find_skills("Du arbetar med Python varje dag", SKILLS)["Python"]


def test_dictionary_size_and_unique_names():
    names = [skill.name for skill in SKILLS]
    assert 60 <= len(names) <= 100
    assert len(names) == len(set(names))


@pytest.mark.parametrize("skill", SKILLS, ids=lambda skill: skill.name)
def test_every_name_and_variant_is_recognized(skill):
    assert recognize(skill.name.lower(), SKILLS) == skill.name
    for variant in skill.variants:
        assert recognize(variant.rstrip("*"), SKILLS) == skill.name


def test_unknown_term_is_not_forced_into_a_skill():
    assert recognize("DuckDB", SKILLS) is None
