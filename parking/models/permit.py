from parking.models.enums import PermitStatus, RequestStatus
from parking.utils import date_time
from parking.utils.validation import vehicle_key


class PermitRequest:
    """A driver's request for a permit in one zone and term (Phase 2 PermitRequest)."""
    def __init__(self, request_id, driver_id, vehicle_id, zone_id, term_id, submitted_at) -> None:
        self._id = request_id
        self._driver_id = driver_id
        self._vehicle_id = vehicle_id
        self._zone_id = zone_id
        self._term_id = term_id
        self._submitted_at = submitted_at
        self._status = RequestStatus.PENDING
        self._rejection_reason = ""
        self._permit_id = 0

    @property
    def id(self):
        return self._id

    @property
    def driver_id(self):
        return self._driver_id

    @property
    def vehicle_id(self):
        return self._vehicle_id

    @property
    def zone_id(self):
        return self._zone_id

    @property
    def term_id(self):
        return self._term_id

    @property
    def submitted_at(self):
        return self._submitted_at

    @property
    def status(self):
        return self._status

    @property
    def rejection_reason(self):
        return self._rejection_reason

    @property
    def permit_id(self):
        return self._permit_id

    def is_undecided(self):
        return self._status in (RequestStatus.PENDING, RequestStatus.WAITLISTED)

    def set_status(self, status) -> None:
        """Pending <-> Waitlisted only (Phase 2 PermitRequest state diagram); anything else raises ValueError."""
        if self._status not in (RequestStatus.PENDING, RequestStatus.WAITLISTED) or \
                status not in (RequestStatus.PENDING, RequestStatus.WAITLISTED):
            raise ValueError(f"Invalid transition {self._status.value} -> {status.value}")
        self._status = status

    def approve(self, permit_id) -> None:
        if self._status != RequestStatus.PENDING:
            raise ValueError(f"Only a Pending request can be approved, not {self._status.value}")
        self._status = RequestStatus.APPROVED
        self._permit_id = permit_id

    def reject(self, reason) -> None:
        if self._status != RequestStatus.PENDING:
            raise ValueError(f"Only a Pending request can be rejected, not {self._status.value}")
        self._status = RequestStatus.REJECTED
        self._rejection_reason = reason


class Permit:
    """A normal term permit. TemporaryPermit (visitor) extends it."""

    def __init__(self, permit_id, owner_id, zone_id, plate, region, valid_from, valid_to) -> None:
        self._id = permit_id
        self._owner_id = owner_id  # the driver, or the host for a visitor permit
        self._zone_id = zone_id
        self._plate = plate
        self._region = region
        self._valid_from = valid_from
        self._valid_to = valid_to
        self._cancelled = False

    @property
    def id(self):
        return self._id

    @property
    def owner_id(self):
        return self._owner_id

    @property
    def zone_id(self):
        return self._zone_id

    @property
    def plate(self):
        return self._plate

    @property
    def region(self):
        return self._region

    @property
    def valid_from(self):
        return self._valid_from

    @property
    def valid_to(self):
        return self._valid_to

    def is_cancelled(self):
        return self._cancelled

    def cancel(self):
        """FR5: returns False if it was already cancelled (so the place is freed only once)."""
        if self._cancelled:
            return False
        self._cancelled = True
        return True

    def get_state(self, now):
        """Matches the Permit state diagram: Upcoming -> Valid -> Expired, or Cancelled."""
        if self._cancelled:
            return PermitStatus.CANCELLED
        t = date_time.parse(now)
        if t < date_time.parse(self._valid_from):
            return PermitStatus.UPCOMING
        if t >= date_time.parse(self._valid_to):  # denied AT the end time
            return PermitStatus.EXPIRED
        return PermitStatus.VALID

    def is_valid_for(self, zone_id, now):
        return zone_id == self._zone_id and self.get_state(now) == PermitStatus.VALID

    def matches_vehicle(self, plate, region):
        return vehicle_key(self._plate, self._region) == vehicle_key(plate, region)

    def kind(self):
        return "Term permit"

    def describe(self):
        return (f"{self.kind()} #{self._id} | zone {self._zone_id} | {self._plate} ({self._region}) | "
                f"{self._valid_from} to {self._valid_to}")

    def restore_cancelled(self, cancelled) -> None:
        self._cancelled = cancelled


class TemporaryPermit(Permit):
    """Visitor permit: a Permit that is only valid for the visit window (Phase 2 inheritance)."""
    def __init__(self, permit_id, host_id, zone_id, plate, region, valid_from, valid_to, visitor_name) -> None:
        super().__init__(permit_id, host_id, zone_id, plate, region, valid_from, valid_to)
        self._visitor_name = visitor_name

    @property
    def visitor_name(self):
        return self._visitor_name

    def kind(self):
        return "Visitor permit"

    def describe(self):
        return super().describe() + f" | visitor: {self._visitor_name}"

    def get_share_details(self):
        """What the host sends to the visitor (FR8)."""
        return (f"Hello {self._visitor_name}, your parking permit #{self.id} is for zone {self.zone_id} "
                f"from {self.valid_from} to {self.valid_to}.")
