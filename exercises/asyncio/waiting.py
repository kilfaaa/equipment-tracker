import asyncio
from time import perf_counter


async def wait_for(delay: float) -> None:
    await asyncio.sleep(delay)

async def main():
    start = perf_counter()
    await wait_for(0.2)
    await wait_for(0.4)
    await wait_for(0.6)

    elapsed = perf_counter() - start
    print(f"Последовательно: {elapsed:.3f} с ")


    start_time = perf_counter()

    async with asyncio.TaskGroup() as group:
        group.create_task(wait_for(0.2))
        group.create_task(wait_for(0.4))
        group.create_task(wait_for(0.6))

    elapsed_1 = perf_counter() - start_time
    print(f"Через группу задач: {elapsed_1:.3f} с ")


asyncio.run(main())