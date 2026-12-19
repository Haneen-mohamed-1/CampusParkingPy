from parking.models.enums import RequestStatus
from parking.utils import date_time


class VisitorRequest:
    """A host's request for a visitor permit (FR8)."""
    def __init__(self, request_id: int, host_id: str, visitor_name: str, plate: str,
                 region: str, zone_id: str, visit_start: str, visit_end: str) -> None:
        self._id = request_id
        self._host_id = host_id
        self._visitor_name = visitor_name
        self._plate = plate
        self._region = region
        self._zone_id = zone_id
        self._visit_start = visit_start
        self._visit_end = visit_end
        self._status = RequestStatus.PENDING
        self._rejection_reason = ""
        self._permit_id = 0

    @property
    def id(self):
        return self._id

    @property
    def host_id(self) -> str:
        return self._host_id

    @property
    def visitor_name(self) -> str:
        return self._visitor_name

    @property
    def plate(self) -> str:
        return self._plate

    @property
    def region(self) -> str:
        return self._region

    @property
    def zone_id(self) -> str:
        return self._zone_id

    @property
    def visit_start(self) -> str:
        return self._visit_start

    @property
    def visit_end(self) -> str:
        return self._visit_end

    @property
    def status(self) -> RequestStatus:
        return self._status

    @property
    def rejection_reason(self) -> str:
        return self._rejection_reason

    @property
    def permit_id(self) -> int:
        return self._permit_id

    def validate(self) -> bool:
        """Phase 2 validate(): all details present and the visit ends after it starts."""
        return (all(str(x).strip() for x in (self._visitor_name, self._plate, self._region, self._zone_id))
                and date_time.is_valid(self._visit_start) and date_time.is_valid(self._visit_end)
                and date_time.before(self._visit_start, self._visit_end))

    def approve(self, permit_id: int) -> None:
        self._status = RequestStatus.APPROVED
        self._permit_id = permit_id

    def reject(self, reason: str) -> None:
        self._status = RequestStatus.REJECTED
        self._rejection_reason = reason

    def restore(self, status: RequestStatus, reason: str, permit_id: int) -> None:
        self._status = status
        self._rejection_reason = reason
        self._permit_id = permit_id
