import httpx
import pytest

from exercises.asyncio.catalog_client import fetch_catalog


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_fetch_catalog_succeeds_on_first_attempt() -> None:
    requests: list[httpx.Request] = []

    async def handle_request(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"items": ["Ноутбук"]})

    transport = httpx.MockTransport(handle_request)

    async with httpx.AsyncClient(transport=transport, timeout=1.0) as client:
        response = await fetch_catalog(client, "https://catalog.test/items")

    assert response.json() == {"items": ["Ноутбук"]}
    assert len(requests) == 1
    assert requests[0].method == "GET"


@pytest.mark.anyio
@pytest.mark.parametrize("first_status", [429, 503])
async def test_fetch_catalog_retries_and_succeeds(first_status: int) -> None:
    requests: list[httpx.Request] = []

    async def handle_request(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        if len(requests) == 1:
            return httpx.Response(first_status)

        return httpx.Response(200, json={"items": ["Ноутбук"]})

    transport = httpx.MockTransport(handle_request)

    async with httpx.AsyncClient(transport=transport, timeout=1.0) as client:
        response = await fetch_catalog(client, "https://catalog.test/items")

    assert response.status_code == 200
    assert response.json() == {"items": ["Ноутбук"]}
    assert len(requests) == 2



@pytest.mark.anyio
async def test_fetch_catalog_stops_after_three_timeouts() -> None:
    attempts = 0

    async def handle_request(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("Имитация таймаута", request=request)

    transport = httpx.MockTransport(handle_request)

    async with httpx.AsyncClient(transport=transport, timeout=1.0) as client:
        with pytest.raises(TimeoutError, match="после трёх попыток"):
            await fetch_catalog(client, "https://catalog.test/items")

    assert attempts == 3


@pytest.mark.anyio
async def test_fetch_catalog_does_not_retry_404() -> None:
    attempts = 0

    async def handle_request(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(404)

    transport = httpx.MockTransport(handle_request)

    async with httpx.AsyncClient(transport=transport, timeout=1.0) as client:
        with pytest.raises(httpx.HTTPStatusError) as error:
            await fetch_catalog(client, "https://catalog.test/items")

    assert error.value.response.status_code == 404
    assert attempts == 1