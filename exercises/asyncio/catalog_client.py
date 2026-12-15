import asyncio

import httpx


async def fetch_catalog(
    client: httpx.AsyncClient,
    url: str,
) -> httpx.Response:
    attempt = 1

    while True:
        try:
            response = await client.get(url)
        except httpx.TimeoutException as exc:
            if attempt == 3:
                raise TimeoutError("Каталог не ответил после трёх попыток") from exc
        else:
            if response.status_code not in {429, 503} or attempt == 3:
                response.raise_for_status()
                return response

        await asyncio.sleep(0.1)
        attempt += 1