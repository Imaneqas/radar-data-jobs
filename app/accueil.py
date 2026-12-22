import os
from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

from radar.chargement import DEFAULT_DB

DB = Path(os.environ.get("RADAR_DB", DEFAULT_DB))
BLUE = {"light": "#257de0", "dark": "#338ced"}


@st.cache_data(ttl=300)
def query(sql: str):
    with duckdb.connect(str(DB), read_only=True) as connection:
        return connection.execute(sql).df()


st.set_page_config(page_title="Radar Data Jobs Europe", page_icon=":material/radar:")
st.title("Quels métiers data recrutent en Suède ?")

if not DB.exists():
    st.info("Aucune donnée pour le moment. Lancez `uv run radar collecte` dans le terminal.")
    st.stop()

jobs = query(
    "SELECT libelle, nb_offres, part FROM analyse_metier WHERE pays = 'SE' ORDER BY nb_offres DESC"
)
source = query("SELECT * FROM analyse_source WHERE source = 'jobtech'")

if jobs.empty:
    st.info("Aucune offre data ou IA active dans la base.")
    st.stop()

total = int(jobs["nb_offres"].sum())
top = jobs.iloc[0]
st.markdown(
    f"**{top.libelle}** arrive en tête, avec {top.nb_offres} annonces sur {total} ({top.part:.0%})."
)

theme = st.context.theme.type or "light"
base = alt.Chart(jobs).encode(
    y=alt.Y("libelle:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320, ticks=False)),
    x=alt.X("nb_offres:Q", title="Nombre d'annonces actives", axis=None),
    tooltip=[
        alt.Tooltip("libelle:N", title="Famille"),
        alt.Tooltip("nb_offres:Q", title="Annonces"),
        alt.Tooltip("part:Q", title="Part", format=".1%"),
    ],
)
bars = base.mark_bar(size=22, cornerRadiusEnd=4, color=BLUE[theme])
labels = base.mark_text(align="left", dx=6, color="#efefef" if theme == "dark" else "#191919")
st.altair_chart(
    (bars + labels.encode(text="nb_offres:Q")).properties(
        height=alt.Step(38), title=f"Annonces actives par famille de métier (n = {total})"
    ),
    width="stretch",
)

with st.expander("Voir les chiffres"):
    st.dataframe(
        jobs.assign(part=jobs["part"] * 100),
        hide_index=True,
        column_config={
            "libelle": "Famille de métier",
            "nb_offres": "Annonces",
            "part": st.column_config.NumberColumn("Part", format="%.1f %%"),
        },
    )

if not source.empty:
    row = source.iloc[0]
    if row.dernier_statut == "echec":
        st.warning("La dernière collecte a échoué : ces chiffres datent de la précédente.")
    st.caption(
        f"Source : Arbetsförmedlingen / JobTech (CC0), collecte du "
        f"{row.derniere_reussite:%d/%m/%Y}. Le métier est déduit du titre de l'annonce. "
        "Une même offre republiée compte plusieurs fois, et une offre au titre inhabituel "
        "peut manquer."
    )
