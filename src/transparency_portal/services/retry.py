from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def async_retry(
    operation: Callable[[], Awaitable[T]],
    *,
    attempts: int = 3,
    initial_delay: float = 0.5,
    retry_for: tuple[type[Exception], ...] = (Exception,),
) -> T:
    last_error: Exception | None = None
    for index in range(1, attempts + 1):
        try:
            return await operation()
        except retry_for as exc:
            last_error = exc
            if index == attempts:
                break
            await asyncio.sleep(initial_delay * (2 ** (index - 1)))
    assert last_error is not None
    raise last_error
