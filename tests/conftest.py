import json
from pathlib import Path

import httpx
import pytest

from radar.chargement import connect


@pytest.fixture
def page():
    path = Path(__file__).parent / "exemples" / "jobtech_search.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def make_client():
    def build(handler):
        return httpx.Client(transport=httpx.MockTransport(handler))

    return build


@pytest.fixture
def db():
    connection = connect(":memory:")
    yield connection
    connection.close()
