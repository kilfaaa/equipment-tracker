import asyncio
from time import perf_counter
import time

async def ticker() -> None:
    start = perf_counter()
    for _ in range(8):
        elapsed = perf_counter() - start
        print(f"Отметка: {elapsed:.3f} с")
        await asyncio.sleep(0.1)

async def wait_for():
    await asyncio.sleep(0.25)
    await asyncio.sleep(0.5)

async def main():
    async with asyncio.TaskGroup() as group:
        group.create_task(ticker())
        group.create_task(wait_for())

asyncio.run(main())