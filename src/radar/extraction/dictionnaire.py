"""Finds skills in an ad with the dictionary of config/competences.yaml."""

import re
from dataclasses import dataclass

CONTEXT = 60


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    variants: tuple[str, ...]
    patterns: tuple[re.Pattern, ...]


def variant_to_regex(variant: str) -> str:
    """Whole word; a space also matches a hyphen; a final star accepts any ending."""
    prefix = variant.endswith("*")
    words = [re.escape(word) for word in variant.rstrip("*").split()]
    return r"(?<!\w)" + r"[\s\-]+".join(words) + (r"\w*" if prefix else r"(?!\w)")


def load_skills(config: dict) -> list[Skill]:
    skills = []
    for category, entries in config["competences"].items():
        for name, rule in entries.items():
            variants = tuple(rule.get("variantes", []))
            patterns = []
            if variants:
                joined = "|".join(variant_to_regex(v) for v in variants)
                patterns.append(re.compile(joined, re.IGNORECASE))
            for pattern in rule.get("motifs", []):
                patterns.append(re.compile(pattern.replace("{langages}", config["langages"])))
            skills.append(Skill(str(name), category, variants, tuple(patterns)))
    return skills


def excerpt(text: str, start: int, end: int) -> str:
    return " ".join(text[max(0, start - CONTEXT) : end + CONTEXT].split())


def locate(text: str, skill: Skill) -> re.Match | None:
    """First place in the text that matches the skill."""
    matches = [m for pattern in skill.patterns if (m := pattern.search(text))]
    return min(matches, key=lambda m: m.start()) if matches else None


def find_skills(text: str, skills: list[Skill]) -> dict[str, str]:
    """Returns each skill found, with the first excerpt that justifies it."""
    found = {}
    for skill in skills:
        if first := locate(text, skill):
            found[skill.name] = excerpt(text, first.start(), first.end())
    return found


def recognize(term: str, skills: list[Skill]) -> str | None:
    """Maps a term typed by the annotator to a skill of the dictionary, if there is one."""
    term = " ".join(term.split())
    for skill in skills:
        if term.casefold() == skill.name.casefold():
            return skill.name
    for skill in skills:
        if any(pattern.fullmatch(term) for pattern in skill.patterns):
            return skill.name
    return None
