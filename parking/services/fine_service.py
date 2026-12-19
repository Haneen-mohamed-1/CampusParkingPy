"""FR10: violations and payment records."""
from parking.models.violation import Violation
from parking.utils import date_time
from parking.utils.result import Result
from parking.services.base import ServiceBase, is_blank


class FineService(ServiceBase):
    """FR10: violations and payment records."""

    def record_violation(self, officer_id, plate, region, rule_code, location, time, evidence_ref):
        if not self._has_role(officer_id, "SecurityOfficer"):
            return Result.fail("Only a security officer can record violations")
        if any(is_blank(x) for x in (plate, region, rule_code, location, evidence_ref)):
            return Result.fail("All violation details are required")
        if not date_time.is_valid(time):
            return Result.fail("Incident time must look like YYYY-MM-DD HH:MM")
        if rule_code not in self._data.fine_amounts:
            return Result.fail(f"Unknown rule code {rule_code}")
        vehicle = next((v for v in self._data.vehicles if v.matches(plate, region)), None)
        if vehicle is None:
            return Result.fail("No registered vehicle with this plate and region")

        amount = self._data.fine_amounts[rule_code]
        violation = Violation(self._data.new_id("violation"), vehicle.id, officer_id, rule_code,
                              location, time, evidence_ref)
        self._data.violations.append(violation)
        self._data.fines.append(violation.create_fine(self._data.new_id("fine"), amount))
        return Result.success(f"Violation #{violation.id} recorded, fine of {amount:g} EGP is Unpaid", violation.id)

    def record_payment(self, admin_id, fine_id, ref):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can record payments")
        fine = next((f for f in self._data.fines if f.id == fine_id), None)
        if fine is None:
            return Result.fail("Unknown fine")
        return fine.mark_paid(ref)

    def view_fines(self, driver_id):
        """A driver only sees fines linked to their own vehicles (NFR2)."""
        my_vehicle_ids = {v.id for v in self._data.vehicles if v.owner_id == driver_id}
        my_violation_ids = {v.id for v in self._data.violations if v.vehicle_id in my_vehicle_ids}
        return [f for f in self._data.fines if f.violation_id in my_violation_ids]

    def get_all_fines(self, admin_id):
        if not self._has_role(admin_id, "Administrator"):
            return []
        return list(self._data.fines)
