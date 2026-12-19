from parking.models.enums import UserCategory
from parking.utils import date_time
from typing import Any, List, Union


class Term:
    """A permit term with start and end date (Phase 2 Term)."""
    def __init__(self, term_id: str, name: str, start: str, end: str) -> None:
        self._id = term_id
        self._name = name
        self._start = start
        self._end = end

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def start(self) -> str:
        return self._start

    @property
    def end(self) -> str:
        return self._end

    def contains(self, at: str) -> bool:
        """Phase 2 Term.contains(date): true from the start until (not including) the end."""
        return date_time.parse(self._start) <= date_time.parse(at) < date_time.parse(self._end)


class WaitingList:
    """Requests waiting for a permit, kept in submission order (FR4, assumption A3).

    It only stores request ids; the requests themselves live in the ParkingSystem.
    """

    def __init__(self) -> None:
        self._ids = []

    def add(self, request_id: int) -> None:
        self._ids.append(request_id)

    def get_position(self, request_id: int) -> int:
        """1-based position, or 0 if the request is not in the list."""
        if request_id in self._ids:
            return self._ids.index(request_id) + 1
        return 0

    def has_waiting(self) -> bool:
        return len(self._ids) > 0

    def promote(self, free_slots: int) -> List[Union[Any, int]]:
        """Removes and returns the oldest requests, up to free_slots of them."""
        promoted = self._ids[:max(free_slots, 0)]
        self._ids = self._ids[len(promoted):]
        return promoted

    @property
    def ids(self) -> List[Union[Any, int]]:
        return list(self._ids)


class PermitRule:
    """The permit limit for one zone + category + term (FR2).

    Each rule owns its own waiting list (composition).
    """

    def __init__(self, zone_id: str, category: UserCategory, term_id: str, limit: int) -> None:
        self._zone_id = zone_id
        self._category = category
        self._term_id = term_id
        self._limit = limit
        self._waiting_list = WaitingList()

    @property
    def zone_id(self) -> str:
        return self._zone_id

    @property
    def category(self) -> UserCategory:
        return self._category

    @property
    def term_id(self) -> str:
        return self._term_id

    @property
    def limit(self) -> int:
        return self._limit

    def set_limit(self, limit: int) -> None:
        self._limit = limit  # the checks are done in ParkingSystem.configure_rule

    @property
    def waiting_list(self) -> WaitingList:
        return self._waiting_list

    def has_room(self, used: int) -> bool:
        """used = approved + pending (FR3)."""
        return used < self._limit

    def same_as(self, zone_id: str, category: UserCategory, term_id: str) -> bool:
        return self._zone_id == zone_id and self._category == category and self._term_id == term_id
