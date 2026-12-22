import os
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

# Local and online versions read the same public file, never the database that holds the ads.
PUBLIC_DB = Path(__file__).resolve().parents[1] / "publication" / "radar_public.duckdb"
DB = Path(os.environ.get("RADAR_DB", PUBLIC_DB))
COUNTRY = "SE"
ROW_HEIGHT = 26
PERCENT = "%.0f%%"


@st.cache_data(ttl=300)
def read(path: str, version: int, sql: str) -> pd.DataFrame:
    """The version is only there to refresh the cache when the database changes."""
    with duckdb.connect(path, read_only=True) as connection:
        return connection.execute(sql).df()


def query(sql: str) -> pd.DataFrame:
    return read(str(DB), DB.stat().st_mtime_ns, sql)


def horizontal_chart(df: pd.DataFrame, category: str, series: list[dict], legend: bool) -> dict:
    # The number formats of ECharts round shares only when they are out of 100.
    df = df.assign(**{s["name"]: df[s["name"]] * 100 for s in series})
    return {
        "legend": {"show": legend, "top": 0},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "grid": {"left": 8, "right": 48, "top": 36 if legend else 8, "bottom": 8},
        "dataset": {"source": df},
        "xAxis": {"type": "value", "axisLabel": {"formatter": PERCENT}},
        "yAxis": {"type": "category", "inverse": True, "axisTick": {"show": False}},
        "series": [
            {**s, "encode": {"x": s["name"], "y": category, "tooltip": [s["name"]]}} for s in series
        ],
    }


def height(df: pd.DataFrame) -> int:
    return 70 + ROW_HEIGHT * len(df)


def figures(df: pd.DataFrame, alt: str) -> None:
    with st.expander("See the figures"):
        shares = {
            name: st.column_config.NumberColumn(name, format="percent")
            for name in df.columns
            if df[name].dtype.kind == "f"
        }
        st.dataframe(df, hide_index=True, column_config=shares, alt=alt)


st.set_page_config(page_title="Data and AI skills in Sweden", page_icon=":material/radar:")
st.title("Which data and AI skills are in demand in Sweden?")

if not DB.exists():
    st.info("No data yet. Run `uv run radar collecte`, then `uv run radar publie`.")
    st.stop()

skills = query(
    f"SELECT competence, type, nb_offres, total, part FROM analyse_competence "
    f"WHERE pays = '{COUNTRY}' ORDER BY nb_offres DESC, competence"
)
if skills.empty:
    st.info("No active data or AI job ad with a recognised skill in the database.")
    st.stop()

total = int(skills["total"].iloc[0])
source = query("SELECT * FROM analyse_source WHERE source = 'jobtech'").iloc[0]
st.markdown(
    f"An analysis of **{total} data and AI job ads** published by the Swedish Public Employment "
    f"Service, collected on {source.derniere_reussite:%d %B %Y}."
)
if source.dernier_statut == "echec":
    st.warning("The last collection failed: these figures come from the previous one.")

score = query("SELECT * FROM analyse_evaluation")
if score.empty:
    st.warning("The current skill dictionary has not been evaluated.")
else:
    st.info(
        f"On the ads checked by hand, {score.precision_outils[0]:.0%} of the tools detected were "
        f"confirmed, but only {score.precision_methodes[0]:.0%} of the methods. "
        "Read figures on methods as rough estimates.",
        title="Tools are more reliable than methods",
        icon=":material/info:",
    )

# 1. Market
st.header("What does the market ask for?", divider="gray")
top = skills.head(20)
first = top.iloc[0]
st.markdown(f"**{first.competence}** comes first, in {first.part:.0%} of the {total} ads.")
chart = pd.DataFrame(
    {
        "Skill": top["competence"],
        "Tool or language": top["part"].where(top["type"] == "tool"),
        "Method or concept": top["part"].where(top["type"] == "method"),
    }
)
bar = {
    "type": "bar",
    "stack": "share",
    "barMaxWidth": 18,
    "label": {"show": True, "position": "right", "formatter": PERCENT},
    "tooltip": {"valueFormatter": PERCENT},
}
st.echarts_chart(
    horizontal_chart(
        chart,
        "Skill",
        [{**bar, "name": "Tool or language"}, {**bar, "name": "Method or concept"}],
        legend=True,
    ),
    height=height(top),
    alt=f"Twenty most cited skills, {first.competence} first with {first.part:.0%} of ads",
)
st.caption(f"Share of ads that mention each skill, n = {total} ads. One ad can mention several.")
figures(
    top.rename(
        columns={
            "competence": "Skill",
            "type": "Type",
            "nb_offres": "Ads",
            "total": "Out of",
            "part": "Share",
        }
    ),
    "Twenty most cited skills with their number of ads",
)

# 2. Job families
st.header("What changes from one job to another?", divider="gray")
by_job = query(
    f"SELECT metier, competence, nb_offres, total, part FROM analyse_competence_metier "
    f"WHERE pays = '{COUNTRY}'"
)
if by_job["metier"].nunique() < 2:
    st.info("Fewer than two job families reach 30 ads, so they are not compared.")
else:
    sizes = by_job.groupby("metier")["total"].first().sort_values(ascending=False)
    wide = by_job.pivot(index="competence", columns="metier", values="part")[sizes.index]
    gap = (wide.max(axis=1) - wide.min(axis=1)).sort_values(ascending=False)
    wide = wide.loc[gap.index[:15]].sort_values(sizes.index[0], ascending=False)
    wide.columns = [f"{job} (n = {sizes[job]})" for job in wide.columns]
    wide = wide.reset_index(names="Skill")
    st.markdown(
        f"The 15 skills that differ most between job families. The widest gap is on "
        f"**{gap.index[0]}**."
    )
    symbols = ["circle", "diamond", "triangle", "rect"]
    dots = [
        {
            "type": "scatter",
            "name": name,
            "symbol": symbols[i % len(symbols)],
            "symbolSize": 13,
            "tooltip": {"valueFormatter": PERCENT},
        }
        for i, name in enumerate(wide.columns[1:])
    ]
    st.echarts_chart(
        horizontal_chart(wide, "Skill", dots, legend=True),
        height=height(wide),
        alt=f"Skills that differ most between job families, widest gap on {gap.index[0]}",
    )
    st.caption(
        "Share of ads in each job family. Only families with at least 30 ads are compared. "
        "With groups this small, a gap of a few points means nothing."
    )
    figures(wide, "Share of ads by skill and job family")

# 3. Associations
st.header("Which skills go together?", divider="gray")
pairs = query(
    f"SELECT competence, associee, nb_offres, total, part, part_ensemble "
    f"FROM analyse_association WHERE pays = '{COUNTRY}' ORDER BY part DESC, associee"
)
if pairs.empty:
    st.info("No skill reaches 30 ads, so associations are not shown.")
else:
    options = [name for name in skills["competence"] if name in set(pairs["competence"])]
    chosen = st.selectbox("Skill", options)
    linked = pairs[pairs["competence"] == chosen].head(12)
    size = int(linked["total"].iloc[0])
    with_chosen = f"Ads asking for {chosen}"
    chart = pd.DataFrame(
        {
            "Skill": linked["associee"],
            with_chosen: linked["part"],
            "All ads": linked["part_ensemble"],
        }
    )
    inside = {**bar["label"], "position": "insideLeft", "color": "#ffffff"}
    marker = {
        "type": "scatter",
        "name": "All ads",
        "symbol": "rect",
        "symbolSize": [4, 20],
        "tooltip": {"valueFormatter": PERCENT},
    }
    st.echarts_chart(
        horizontal_chart(
            chart, "Skill", [{**bar, "name": with_chosen, "label": inside}, marker], legend=True
        ),
        height=height(chart),
        alt=f"Skills most often requested with {chosen}, first {linked['associee'].iloc[0]}",
    )
    st.caption(
        f"Among the {size} ads that mention {chosen}, share that also mention each skill. "
        "The marker shows the share in all ads: a bar well past it suggests that they go together."
    )
    figures(
        linked.drop(columns="competence").rename(
            columns={
                "associee": "Skill",
                "nb_offres": "Ads",
                "total": "Out of",
                "part": "Share",
                "part_ensemble": "Share in all ads",
            }
        ),
        f"Skills requested together with {chosen}",
    )

# 4. Method
st.header("Where do these figures come from?", divider="gray")
jobs = query(
    f"SELECT metier, nb_offres, part FROM analyse_metier WHERE pays = '{COUNTRY}' "
    f"ORDER BY nb_offres DESC"
)
with st.container(horizontal=True):
    st.metric("Ads read", int(source.nb_annonces_lues), border=True)
    st.metric("Data and AI ads kept", total, border=True)
    st.metric("Last collection", f"{source.derniere_reussite:%d %b %Y}", border=True)

st.subheader("Ads by job family")
job_chart = pd.DataFrame({"Job family": jobs["metier"], "Share": jobs["part"]})
st.echarts_chart(
    horizontal_chart(job_chart, "Job family", [{**bar, "name": "Share"}], legend=False),
    height=height(jobs),
    alt=f"Ads by job family, {jobs['metier'].iloc[0]} first with {jobs['nb_offres'].iloc[0]} ads",
)
st.caption(f"The job family is deduced from the ad title, n = {total} ads.")
figures(
    jobs.rename(columns={"metier": "Job family", "nb_offres": "Ads", "part": "Share"}),
    "Number of ads by job family",
)

st.subheader("How reliable is the skill detection?")
if score.empty:
    st.markdown("There is no score for the current dictionary.")
else:
    row = score.iloc[0]
    with st.container(horizontal=True):
        st.metric("Precision", f"{row.precision_:.0%}", border=True)
        st.metric("Precision, tools", f"{row.precision_outils:.0%}", border=True)
        st.metric("Precision, methods", f"{row.precision_methodes:.0%}", border=True)
        st.metric("Recall", f"{row.rappel:.0%}", border=True)
        st.metric("Ads annotated", int(row.offres), border=True)
    st.markdown(
        "Skills are found with a dictionary, compared here with ads annotated by hand. "
        "Precision is probably underestimated: many skills counted as errors are written in the "
        "ad but were missed by the annotation. By how much is unknown. "
        "Known errors remain, such as a degree in statistics counted as a skill."
    )

st.subheader("Limits")
st.markdown(
    "- One source, one country: ads from the public employment service do not describe the whole "
    "Swedish market.\n"
    "- Ads are found with a list of searches, so a job with an unusual title can be missing.\n"
    "- An ad published twice is counted twice.\n"
    "- A skill mentioned in an ad is not always a requirement."
)
st.caption("Source: Arbetsförmedlingen / JobTech, job ads under CC0 licence.")
