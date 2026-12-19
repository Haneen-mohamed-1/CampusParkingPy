from parking.models.enums import FineStatus
from parking.utils.result import Result


class Fine:
    """Fine created from a Violation; can be marked Paid once (FR10)."""
    def __init__(self, fine_id: int, violation_id: int, amount: int) -> None:
        self._id = fine_id
        self._violation_id = violation_id
        self._amount = amount
        self._status = FineStatus.UNPAID
        self._payment_ref = ""

    @property
    def id(self) -> int:
        return self._id

    @property
    def violation_id(self) -> int:
        return self._violation_id

    @property
    def amount(self) -> int:
        return self._amount

    @property
    def status(self) -> FineStatus:
        return self._status

    @property
    def payment_ref(self) -> str:
        return self._payment_ref

    def mark_paid(self, ref: str) -> Result:
        """FR10: needs a non-empty external reference, and can only be settled once.

        No money moves through the system; we only record the payment.
        """
        if self._status == FineStatus.PAID:
            return Result.fail("This fine is already paid")
        if not isinstance(ref, str) or not ref.strip():
            return Result.fail("Payment reference can't be empty")
        self._status = FineStatus.PAID
        self._payment_ref = ref
        return Result.success("Fine marked as Paid")

    def restore(self, status: FineStatus, ref: str) -> None:
        self._status = status
        self._payment_ref = ref


class Violation:
    """A violation recorded by security with rule code, location, time and evidence (FR10)."""
    def __init__(self, violation_id: int, vehicle_id: int, officer_id: str, rule_code: str,
                 location: str, incident_time: str, evidence_ref: str) -> None:
        self._id = violation_id
        self._vehicle_id = vehicle_id
        self._officer_id = officer_id
        self._rule_code = rule_code
        self._location = location
        self._incident_time = incident_time
        self._evidence_ref = evidence_ref

    @property
    def id(self) -> int:
        return self._id

    @property
    def vehicle_id(self) -> int:
        return self._vehicle_id

    @property
    def officer_id(self) -> str:
        return self._officer_id

    @property
    def rule_code(self) -> str:
        return self._rule_code

    @property
    def location(self) -> str:
        return self._location

    @property
    def incident_time(self) -> str:
        return self._incident_time

    @property
    def evidence_ref(self) -> str:
        return self._evidence_ref

    def create_fine(self, fine_id: int, amount: int) -> Fine:
        """Each violation creates exactly one fine (composition)."""
        return Fine(fine_id, self._id, amount)
