"""Local page to annotate the sample by hand. It never shows what the dictionary finds."""

import os
from pathlib import Path

import streamlit as st

from radar.chargement import read_config
from radar.extraction.dictionnaire import load_skills
from radar.extraction.echantillon import FOLDER, read_annotations, read_sample, write_annotations
from radar.extraction.evaluation import read_reference, split_terms

folder = Path(os.environ.get("RADAR_ANNOTATION", FOLDER))
st.set_page_config(page_title="Annotation", page_icon=":material/edit_note:", layout="wide")

try:
    ads = read_sample(folder)
    rows = read_annotations(folder)
except FileNotFoundError:
    st.info("Aucun échantillon. Lancez `uv run radar echantillon` dans le terminal.")
    st.stop()

skills = load_skills(read_config("competences"))
by_id = {row["offre_id"]: row for row in rows}


def next_to_do(start: int = 0) -> int:
    order = [*range(start, len(ads)), *range(start)]
    return next((i for i in order if by_id[ads[i]["offre_id"]]["termine"] != "oui"), start)


if "number" not in st.session_state:
    st.session_state.number = next_to_do() + 1

done = sum(by_id[ad["offre_id"]]["termine"] == "oui" for ad in ads)
st.progress(done / len(ads), text=f"{done} offres terminées sur {len(ads)}")


def save() -> None:
    row["competences"] = ", ".join(split_terms(st.session_state[key]))
    row["termine"] = "oui"
    write_annotations(rows, folder)
    st.session_state.number = next_to_do(st.session_state.number % len(ads)) + 1


left, right = st.columns([3, 2], gap="large")
with right:
    st.number_input("Offre n°", 1, len(ads), key="number")
    ad = ads[st.session_state.number - 1]
    row = by_id[ad["offre_id"]]
    key = f"text-{ad['offre_id']}"
    typed = st.text_area(
        "Compétences techniques, séparées par des virgules",
        value=row["competences"],
        key=key,
        height=200,
        help="Laisser vide si l'annonce n'en cite aucune.",
    )
    known, unknown = read_reference(typed, skills)
    if known:
        st.caption("Reconnues : " + ", ".join(sorted(known)))
    if unknown:
        st.caption("Hors liste, gardées telles quelles : " + ", ".join(sorted(unknown)))
    st.button("Enregistrer et passer à la suivante", type="primary", on_click=save)
    if row["termine"] == "oui":
        st.success("Offre déjà terminée. Enregistrer la remplace.")
    with st.expander("Compétences suivies par le projet"):
        for category in dict.fromkeys(skill.category for skill in skills):
            names = [skill.name for skill in skills if skill.category == category]
            st.markdown(f"**{category} :** {', '.join(names)}")

with left:
    st.subheader(ad["titre"])
    st.caption(f"{ad['entreprise']} · {'anglais' if ad['langue'] == 'en' else 'suédois'}")
    st.link_button("Voir l'annonce d'origine", ad["url"])
    with st.container(height=650):
        st.text(ad["texte"])
