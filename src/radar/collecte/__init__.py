"""One module per source. Each exposes collect(queries, client) -> CollectionResult."""

from radar.collecte.base import CollectionError, CollectionResult
from radar.collecte.jobtech import collect as collect_jobtech

SOURCES = {"jobtech": collect_jobtech}

__all__ = ["SOURCES", "CollectionError", "CollectionResult"]
