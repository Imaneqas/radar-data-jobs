import httpx
import pytest

from radar.collecte.base import MAX_ATTEMPTS, CollectionError
from radar.collecte.jobtech import collect


def no_sleep(_):
    pass


def test_reads_a_recorded_response(page, make_client):
    client = make_client(lambda request: httpx.Response(200, json=page))
    result = collect(["data"], client, no_sleep)
    assert sorted(result.offers) == ["90000001", "90000002", "90000003"]
    assert result.complete


def test_same_ad_found_by_two_queries_is_kept_once(page, make_client):
    client = make_client(lambda request: httpx.Response(200, json=page))
    assert len(collect(["data", "analyst"], client, no_sleep).offers) == 3


def test_reads_every_page(page, make_client):
    ad = page["hits"][0]

    def handler(request):
        offset = int(request.url.params["offset"])
        ids = range(offset, min(offset + 100, 150))
        hits = [{**ad, "id": str(i)} for i in ids]
        return httpx.Response(200, json={"total": {"value": 150}, "hits": hits})

    result = collect(["data"], make_client(handler), no_sleep)
    assert len(result.offers) == 150
    assert result.complete


def test_missing_ads_make_the_collection_incomplete(page, make_client):
    page["total"]["value"] = 5
    client = make_client(lambda request: httpx.Response(200, json=page))
    assert not collect(["data"], client, no_sleep).complete


def test_recovers_from_a_temporary_error(page, make_client):
    responses = [httpx.Response(503), httpx.Response(429), httpx.Response(200, json=page)]
    client = make_client(lambda request: responses.pop(0))
    assert len(collect(["data"], client, no_sleep).offers) == 3


def test_stops_after_three_failures(make_client):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(500)

    with pytest.raises(CollectionError):
        collect(["data"], make_client(handler), no_sleep)
    assert len(calls) == MAX_ATTEMPTS


def test_unexpected_format_is_an_error(page, make_client):
    del page["hits"][0]["headline"]
    client = make_client(lambda request: httpx.Response(200, json=page))
    with pytest.raises(CollectionError):
        collect(["data"], client, no_sleep)
