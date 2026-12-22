# Radar Data Jobs Europe

Which data and AI skills are in demand in Northern and Western Europe, and how do they differ from one country to another?

**Status:** step 1. Swedish job ads are collected from JobTech and one view is available. Skills are extracted with a dictionary, evaluated on 30 hand-annotated ads (precision 64%, recall 86%; precision is likely underestimated, see the evaluation). Skill figures are not shown in the app yet.

## Setup (Windows, PowerShell)

```powershell
winget install --id astral-sh.uv -e
```

Open a new terminal in the project folder, then:

```powershell
uv sync
```

Collect the ads (about one minute, no key needed), then open the app:

```powershell
uv run radar collecte
```

```powershell
uv run streamlit run app/accueil.py
```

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
