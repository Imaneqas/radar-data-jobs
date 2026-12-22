"""Draws the ads Imane annotates by hand. They must never be used to write the dictionary."""

import csv
import json
import random
import re
from pathlib import Path

import duckdb

from radar.chargement import ROOT

FOLDER = ROOT / "data" / "annotation"
SAMPLE_FILE = "echantillon.json"
ANNOTATION_FILE = "annotations.csv"
COLUMNS = ["offre_id", "langue", "competences", "termine"]
SEED = 2026
NEAR_DUPLICATE = 0.5
# The draw is random and alternates languages, so its first ads are a valid sample too.
TARGET = 30


def shingles(text: str, size: int = 5) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + size]) for i in range(len(words) - size + 1)}


def similarity(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def draw(ads: list[dict], per_language: int, seed: int = SEED) -> tuple[list[dict], list[str]]:
    """Returns the sample, alternating languages, and the ids too similar to it."""
    ads = sorted(ads, key=lambda ad: ad["offre_id"])
    random.Random(seed).shuffle(ads)
    prints = {ad["offre_id"]: shingles(ad["texte"]) for ad in ads}

    def close(ad, others):
        mine = prints[ad["offre_id"]]
        return any(similarity(mine, prints[o["offre_id"]]) >= NEAR_DUPLICATE for o in others)

    chosen: dict[str, list[dict]] = {"en": [], "sv": []}
    for ad in ads:
        group = chosen.get(ad["langue"])
        if group is None or len(group) == per_language:
            continue
        if not close(ad, chosen["en"] + chosen["sv"]):
            group.append(ad)
    if any(len(group) < per_language for group in chosen.values()):
        raise ValueError("Pas assez d'offres différentes dans une des langues")
    sample = [ad for pair in zip(chosen["en"], chosen["sv"], strict=True) for ad in pair]
    ids = {ad["offre_id"] for ad in sample}
    similar = [ad["offre_id"] for ad in ads if ad["offre_id"] not in ids and close(ad, sample)]
    return sample, similar


def create(
    connection: duckdb.DuckDBPyConnection, folder: Path = FOLDER, per_language: int = 50
) -> int:
    if (folder / SAMPLE_FILE).exists() or (folder / ANNOTATION_FILE).exists():
        raise FileExistsError(f"Un échantillon existe déjà dans {folder}")
    cursor = connection.execute(
        "SELECT offre_id, langue, titre, entreprise, url, texte "
        "FROM offre INNER JOIN offre_texte USING (offre_id) WHERE NOT disparue"
    )
    names = [column[0] for column in cursor.description]
    sample, similar = draw(
        [dict(zip(names, row, strict=True)) for row in cursor.fetchall()], per_language
    )
    folder.mkdir(parents=True, exist_ok=True)
    content = {"graine": SEED, "offres": sample, "trop_proches": similar}
    (folder / SAMPLE_FILE).write_text(
        json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    write_annotations(
        [{"offre_id": ad["offre_id"], "langue": ad["langue"]} for ad in sample], folder
    )
    return len(sample)


def read_sample(folder: Path = FOLDER) -> list[dict]:
    """The ads to annotate: the first TARGET of the draw. The others stay in reserve."""
    content = json.loads((folder / SAMPLE_FILE).read_text(encoding="utf-8"))
    return content["offres"][:TARGET]


def read_annotations(folder: Path = FOLDER) -> list[dict[str, str]]:
    with (folder / ANNOTATION_FILE).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))


def write_annotations(rows: list[dict[str, str]], folder: Path = FOLDER) -> None:
    """Writes a temporary file first: an interruption never damages the annotations."""
    temporary = folder / (ANNOTATION_FILE + ".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, delimiter=";", restval="")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(folder / ANNOTATION_FILE)
