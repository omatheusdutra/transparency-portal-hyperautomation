from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter


class TimingRecorder:
    def __init__(self) -> None:
        self.timings: dict[str, int] = {}

    @contextmanager
    def track(self, stage: str) -> Iterator[None]:
        started = perf_counter()
        try:
            yield
        finally:
            self.timings[stage] = int((perf_counter() - started) * 1000)
