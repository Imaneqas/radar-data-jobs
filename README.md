# Radar Data Jobs Europe

Which data and AI skills are in demand in Sweden?

A Python pipeline that collects job ads from an open API, removes contact details, stores them with their history in DuckDB, extracts skills with a dictionary, and shows the results in Streamlit.

**Status:** Sweden only (JobTech), runs locally. Other countries are planned.

**How reliable is it?** Skill extraction was compared with 30 ads annotated by hand: precision 64%, recall 86%. Precision is 88% on tools but 27% on methods and concepts, so figures on methods are rough estimates. Precision is likely underestimated, see the [evaluation](docs/evaluation.md).

## Setup (Windows, PowerShell)

```powershell
winget install --id astral-sh.uv -e
```

Open a new terminal in the project folder, then:

```powershell
uv sync
```

The app opens with the published figures:

```powershell
uv run streamlit run app/streamlit_app.py
```

To refresh them, collect the ads (about one minute, no key needed), then export the aggregated figures:

```powershell
uv run radar collecte
```

```powershell
uv run radar publie
```

The full database, with the text of the ads, stays in `data/` and is never committed. Only `publication/radar_public.duckdb` is.

## Development

Rebuild the tables after editing a rule in `config/` or `sql/`, without calling the API:

```powershell
uv run radar transforme
```

```powershell
uv run pytest
```

```powershell
uv run ruff check .
```

## Documentation

- [Data sources and terms of use](docs/sources.md) (in French)
- [Evaluation of the skill extraction](docs/evaluation.md) (in French)
- [Design decisions](docs/decisions.md) (in French)

Built with the help of Claude Code.
