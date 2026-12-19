"""The system asks a Clock for the current time instead of calling datetime.now() directly.

The program uses SystemClock; the tests use FixedClock so they can set any time
(for example the exact second a permit expires).
"""
from abc import ABC, abstractmethod
from datetime import datetime


class Clock(ABC):
    """Abstract time source so tests can use a fixed clock."""
    @abstractmethod
    def now(self) -> None:
        """Current time as "YYYY-MM-DD HH:MM:SS"."""


class SystemClock(Clock):
    """Clock that returns the real current time."""
    def now(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class FixedClock(Clock):
    """Clock with a controllable time, used by tests and the replay demo."""
    def __init__(self, time: str) -> None:
        self._time = time

    def now(self) -> str:
        return self._time

    def set(self, time: str) -> None:
        self._time = time
