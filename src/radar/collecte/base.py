import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

MAX_ATTEMPTS = 3
PAUSE_SECONDS = 0.5


class CollectionError(Exception):
    """The source could not be read. Nothing from this run may be used."""


@dataclass
class CollectionResult:
    offers: dict[str, dict[str, Any]] = field(default_factory=dict)
    complete: bool = True


def get_json(
    client: httpx.Client,
    url: str,
    params: dict[str, Any],
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """GET with a pause before each call; gives up after MAX_ATTEMPTS failures."""
    last_error = ""
    for attempt in range(MAX_ATTEMPTS):
        sleep(PAUSE_SECONDS * 2**attempt)
        try:
            response = client.get(url, params=params)
        except httpx.TransportError as error:
            last_error = f"{type(error).__name__}: {error}"
            continue
        if response.status_code == 429 or response.status_code >= 500:
            last_error = f"HTTP {response.status_code}"
            continue
        if response.is_error:
            raise CollectionError(f"HTTP {response.status_code} on {url}")
        try:
            return response.json()
        except ValueError as error:
            raise CollectionError(f"Invalid JSON from {url}") from error
    raise CollectionError(f"{MAX_ATTEMPTS} failed attempts on {url} ({last_error})")
