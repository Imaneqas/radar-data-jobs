"""Compares the dictionary with the ads annotated by hand."""

import json
import random
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from radar.chargement import EVALUATION, ROOT, dictionary_fingerprint, read_config
from radar.extraction.dictionnaire import Skill, find_skills, load_skills, recognize
from radar.extraction.echantillon import FOLDER, read_annotations, read_sample

REPORT = ROOT / "docs" / "evaluation.md"
START, END = "<!-- scores : début -->", "<!-- scores : fin -->"


class UnfinishedAnnotation(Exception):
    pass


@dataclass
class Score:
    ads: int = 0
    correct: int = 0
    wrong: Counter = field(default_factory=Counter)
    missed: Counter = field(default_factory=Counter)
    unknown: Counter = field(default_factory=Counter)
    per_ad: list[tuple[int, int, int]] = field(default_factory=list)

    def add(self, expected: set[str], unknown: set[str], found: set[str]) -> None:
        self.ads += 1
        self.correct += len(expected & found)
        self.wrong.update(found - expected)
        self.missed.update(expected - found)
        self.unknown.update(unknown)
        correct = len(expected & found)
        self.per_ad.append((correct, len(found), len(expected | unknown)))

    @property
    def precision(self) -> float:
        return ratio(self.correct, self.correct + self.wrong.total())

    @property
    def recall(self) -> float:
        """Skills missing from the dictionary count as missed."""
        return ratio(self.correct, self.correct + self.missed.total() + self.unknown.total())

    @property
    def recall_in_dictionary(self) -> float:
        return ratio(self.correct, self.correct + self.missed.total())

    @property
    def f1(self) -> float:
        return ratio(2 * self.precision * self.recall, self.precision + self.recall)


def interval(per_ad: list[tuple[int, int, int]], whole: int, draws: int = 2000) -> str:
    """95% bootstrap interval. Whole ads are redrawn, as skills of one ad are not independent."""
    rng = random.Random(0)
    values = []
    for _ in range(draws):
        ads = rng.choices(per_ad, k=len(per_ad))
        values.append(ratio(sum(ad[0] for ad in ads), sum(ad[whole] for ad in ads)))
    values.sort()
    return f"{values[int(draws * 0.025)]:.0%} à {values[int(draws * 0.975)]:.0%}"


def ratio(part: float, whole: float) -> float:
    return part / whole if whole else 0.0


def split_terms(text: str) -> list[str]:
    return [term.strip() for term in text.replace("\n", ",").split(",") if term.strip()]


def read_reference(text: str, skills: list[Skill]) -> tuple[set[str], set[str]]:
    """Returns the skills recognized and the terms missing from the dictionary."""
    known, unknown = set(), set()
    for term in split_terms(text):
        name = recognize(term, skills)
        if name:
            known.add(name)
        else:
            unknown.add(term.casefold())
    return known, unknown


def evaluate(sample: list[dict], annotations: list[dict], skills: list[Skill]) -> dict[str, Score]:
    done = {row["offre_id"]: row for row in annotations if row["termine"] == "oui"}
    remaining = sum(ad["offre_id"] not in done for ad in sample)
    if remaining:
        raise UnfinishedAnnotation(f"Il reste {remaining} offres à annoter sur {len(sample)}")
    scores = {"Toutes": Score(), "Anglais": Score(), "Suédois": Score()}
    for ad in sample:
        expected, unknown = read_reference(done[ad["offre_id"]]["competences"], skills)
        found = set(find_skills(ad["texte"], skills))
        for name in ("Toutes", "Anglais" if ad["langue"] == "en" else "Suédois"):
            scores[name].add(expected, unknown, found)
    return scores


def render(scores: dict[str, Score]) -> str:
    def top(counter: Counter) -> str:
        return ", ".join(f"{name} ({count})" for name, count in counter.most_common(10)) or "aucune"

    lines = [
        f"Mesuré le {date.today():%d/%m/%Y}, dictionnaire `{dictionary_fingerprint()}`.",
        "",
        "| Offres | Nombre | Précision | Rappel | F1 | Rappel hors compétences absentes |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {name} | {s.ads} | {s.precision:.1%} | {s.recall:.1%} | {s.f1:.1%} "
        f"| {s.recall_in_dictionary:.1%} |"
        for name, s in scores.items()
    ]
    total = scores["Toutes"]
    lines += [
        "",
        f"- **Intervalle à 95 % :** précision {interval(total.per_ad, 1)}, "
        f"rappel {interval(total.per_ad, 2)}",
        f"- **Trouvées à tort le plus souvent :** {top(total.wrong)}",
        f"- **Manquées le plus souvent :** {top(total.missed)}",
        f"- **Absentes du dictionnaire :** {top(total.unknown)}",
    ]
    return "\n".join(lines)


def precision_by_type(score: Score, found: Counter, methods: set[str]) -> dict[str, float]:
    """Tools are named the same way everywhere, methods are not: one average would hide that."""
    result = {}
    for kind in ("outils", "methodes"):
        names = [name for name in found if (name in methods) == (kind == "methodes")]
        total = sum(found[name] for name in names)
        result[kind] = ratio(total - sum(score.wrong[name] for name in names), total)
    return result


def write_report(folder: Path = FOLDER, report: Path = REPORT) -> str:
    skills = load_skills(read_config("competences"))
    sample = read_sample(folder)
    scores = evaluate(sample, read_annotations(folder), skills)
    total = scores["Toutes"]
    found = Counter(name for ad in sample for name in find_skills(ad["texte"], skills))
    by_type = precision_by_type(total, found, set(read_config("libelles_en")["methodes"]))
    result = render(scores) + (
        f"\n- **Précision par type :** {by_type['outils']:.1%} sur les outils et langages, "
        f"{by_type['methodes']:.1%} sur les méthodes et notions"
    )
    summary = {
        "dictionnaire": dictionary_fingerprint(),
        "offres": total.ads,
        "precision": round(total.precision, 4),
        "rappel": round(total.recall, 4),
        "f1": round(total.f1, 4),
        "precision_outils": round(by_type["outils"], 4),
        "precision_methodes": round(by_type["methodes"], 4),
    }
    summary_path = report.with_name(EVALUATION.name)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    text = report.read_text(encoding="utf-8")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    report.write_text(f"{before}{START}\n{result}\n{END}{after}", encoding="utf-8", newline="\n")
    return result
