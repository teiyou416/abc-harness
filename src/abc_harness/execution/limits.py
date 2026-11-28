"""Per-task limits: active runtime, LLM calls, and, on the Modal runner, cloud spend (AGENTS.md hard rule 4)."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from abc_harness.execution.money import usd_in_jpy

DEFAULT_TIME_LIMIT_SECONDS = 2 * 60 * 60
DEFAULT_LLM_CALL_LIMIT = 500
DEFAULT_CLOUD_LIMIT_USD = 3.0  # about an hour of 8 default sandboxes at once


class LimitReached(Exception):
    """Raised when a task exhausts one of its limits."""

    def __init__(self, limit: str, detail: str) -> None:
        super().__init__(f"{limit} limit reached: {detail}")
        self.limit = limit


class Budget:
    """Tracks active runtime and LLM calls for one task.

    Active runtime excludes time spent inside `waiting_for_human()`, so a
    researcher who reads a plan slowly does not use up simulation time, and
    time spent inside `parsing_pdf()`: the limit exists to stop a model that
    spins, and a PDF parse is not the model working. The parser has its own
    timeout instead (`literature.pdf.PARSE_TIMEOUT_SECONDS`).
    """

    def __init__(
        self,
        time_limit_seconds: float = DEFAULT_TIME_LIMIT_SECONDS,
        llm_call_limit: int = DEFAULT_LLM_CALL_LIMIT,
        clock: Callable[[], float] = time.monotonic,
        cloud_limit_usd: float = DEFAULT_CLOUD_LIMIT_USD,
    ) -> None:
        self.time_limit_seconds = time_limit_seconds
        self.llm_call_limit = llm_call_limit
        self.cloud_limit_usd = cloud_limit_usd
        self.cloud_usd = 0.0  # estimated spend on cloud sandboxes, at list prices
        self.llm_calls = 0
        self.waiting_seconds = 0.0
        self.parsing_seconds = 0.0
        self._clock = clock
        self._started = clock()

    @property
    def active_seconds(self) -> float:
        return self._clock() - self._started - self.waiting_seconds - self.parsing_seconds

    @property
    def remaining_seconds(self) -> float:
        return self.time_limit_seconds - self.active_seconds

    @contextmanager
    def waiting_for_human(self) -> Iterator[None]:
        began = self._clock()
        try:
            yield
        finally:
            self.waiting_seconds += self._clock() - began

    @contextmanager
    def parsing_pdf(self) -> Iterator[None]:
        began = self._clock()
        try:
            yield
        finally:
            self.parsing_seconds += self._clock() - began

    def check_time(self) -> None:
        if self.remaining_seconds <= 0:
            raise LimitReached("time", f"{self.active_seconds:.1f}s of {self.time_limit_seconds:.0f}s active runtime")

    def check_cloud(self) -> None:
        """Checked before and after each sandbox, so a task can pass its limit by at most one sandbox's cost."""
        if self.cloud_usd >= self.cloud_limit_usd:
            raise LimitReached("cloud_spend", f"an estimated {usd_in_jpy(self.cloud_usd)} of "
                                              f"{usd_in_jpy(self.cloud_limit_usd)} spent on cloud sandboxes")  # fmt: skip

    def count_llm_call(self) -> None:
        if self.llm_calls >= self.llm_call_limit:
            raise LimitReached("llm_calls", f"{self.llm_calls} of {self.llm_call_limit} calls used")
        self.llm_calls += 1
