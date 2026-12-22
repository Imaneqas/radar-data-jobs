"""JobTech JobSearch, Swedish Public Employment Service. See docs/sources.md."""

import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from radar.anonymisation import anonymize
from radar.collecte.base import CollectionError, CollectionResult, get_json

URL = "https://jobsearch.api.jobtechdev.se/search"
PAGE_SIZE = 100


class Employer(BaseModel):
    name: str | None


class Address(BaseModel):
    municipality: str | None
    country: str | None


class Ad(BaseModel):
    """Only the fields we rely on: a missing or mistyped one stops the collection."""

    id: str
    headline: str
    webpage_url: str
    publication_date: datetime
    application_deadline: datetime | None
    employer: Employer
    workplace_address: Address


class Total(BaseModel):
    value: int


class Page(BaseModel):
    total: Total
    hits: list[dict[str, Any]]


def collect(
    queries: list[str], client: httpx.Client, sleep: Callable[[float], None] = time.sleep
) -> CollectionResult:
    result = CollectionResult()
    for query in queries:
        seen: set[str] = set()
        offset = 0
        while True:
            params = {"q": query, "limit": PAGE_SIZE, "offset": offset}
            try:
                page = Page.model_validate(get_json(client, URL, params, sleep))
                ads = [(Ad.model_validate(hit), hit) for hit in page.hits]
            except ValidationError as error:
                raise CollectionError(f"Unexpected JobTech response: {error}") from error
            for ad, raw in ads:
                seen.add(ad.id)
                result.offers[ad.id] = anonymize(raw)
            offset += PAGE_SIZE
            if not page.hits or offset >= page.total.value:
                break
        if len(seen) < page.total.value:
            result.complete = False
    return result
