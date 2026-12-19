"""Phase 2 ParkingSystem control class: a facade over focused services.

The facade keeps the Phase 2 workflow method names so the sequence diagram workflows
still start here. A single-process lock makes check-and-write actions atomic
relative to other calls through this instance.
"""

from functools import wraps
from threading import RLock
from typing import Any, List, Optional, Union

from parking.models.error_log import ErrorLog
from parking.models.user import Administrator, Driver, FacilitiesStaff, ITStaff, SecurityOfficer
from parking.models.vehicle import Vehicle
from parking.services.fine_service import FineService
from parking.services.gate_service import GateService
from parking.services.identity_service import IdentityService
from parking.services.permit_service import PermitService
from parking.services.vehicle_service import VehicleService
from parking.services.visitor_service import VisitorService
from parking.services.zone_service import ZoneService
from parking.utils.result import Result


def _serialized(method):
    """Serialize a complete service call; not a multi-process database lock."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


class ParkingSystem:
    """Coordinates the same model and clock across the Phase 2 workflows."""

    def __init__(self, data, clock) -> None:
        self._data = data
        self._clock = clock
        self._lock = RLock()
        self._vehicle_service = VehicleService(data, clock)
        self._permit_service = PermitService(data, clock)
        self._zone_service = ZoneService(data, clock)
        self._visitor_service = VisitorService(data, clock)
        self._gate_service = GateService(data, clock)
        self._fine_service = FineService(data, clock)
        self._identity_service = IdentityService(data, clock)

    @property
    def data(self):
        return self._data

    def now(self):
        """Current time from the injected clock."""
        return self._clock.now()

    @_serialized
    def find_user(self, user_id):
        """Facade for IdentityService.find_user; serialized by the system lock."""
        return self._identity_service.find_user(user_id)

    @_serialized
    def find_permit(self, permit_id):
        """Facade for PermitService.find_permit; serialized by the system lock."""
        return self._permit_service.find_permit(permit_id)

    @_serialized
    def register_vehicle(self, driver_id: str,
                         plate: Optional[Union[int, str]], region: str, vehicle_type: str) -> Result:
        """Facade for VehicleService.register_vehicle; serialized by the system lock."""
        return self._vehicle_service.register_vehicle(driver_id, plate, region, vehicle_type)

    @_serialized
    def get_vehicles_of(self, driver_id: str) -> List[Vehicle]:
        """Facade for VehicleService.get_vehicles_of; serialized by the system lock."""
        return self._vehicle_service.get_vehicles_of(driver_id)

    @_serialized
    def add_term(self, admin_id, term_id, name, start, end):
        """Facade for PermitService.add_term; serialized by the system lock."""
        return self._permit_service.add_term(admin_id, term_id, name, start, end)

    @_serialized
    def configure_rule(self, admin_id, zone_id, category, term_id, limit):
        """Facade for PermitService.configure_rule; serialized by the system lock."""
        return self._permit_service.configure_rule(admin_id, zone_id, category, term_id, limit)

    @_serialized
    def apply_for_permit(self, driver_id, vehicle_id, zone_id, term_id):
        """Facade for PermitService.apply_for_permit; serialized by the system lock."""
        return self._permit_service.apply_for_permit(driver_id, vehicle_id, zone_id, term_id)

    @_serialized
    def check_eligibility(self, request_id) -> Result:
        """Facade for PermitService.check_eligibility; serialized by the system lock."""
        return self._permit_service.check_eligibility(request_id)

    @_serialized
    def approve_request(self, admin_id, request_id):
        """Facade for PermitService.approve_request; serialized by the system lock."""
        return self._permit_service.approve_request(admin_id, request_id)

    @_serialized
    def reject_request(self, admin_id, request_id, reason):
        """Facade for PermitService.reject_request; serialized by the system lock."""
        return self._permit_service.reject_request(admin_id, request_id, reason)

    @_serialized
    def get_waiting_position(self, request_id, driver_id=None):
        """Facade for PermitService.get_waiting_position; serialized by the system lock."""
        return self._permit_service.get_waiting_position(request_id, driver_id)

    @_serialized
    def get_requests_of(self, driver_id):
        """Facade for PermitService.get_requests_of; serialized by the system lock."""
        return self._permit_service.get_requests_of(driver_id)

    @_serialized
    def get_pending_requests(self, admin_id):
        """Facade for PermitService.get_pending_requests; serialized by the system lock."""
        return self._permit_service.get_pending_requests(admin_id)

    @_serialized
    def cancel_permit(self, user_id, permit_id, confirmed):
        """Facade for PermitService.cancel_permit; serialized by the system lock."""
        return self._permit_service.cancel_permit(user_id, permit_id, confirmed)

    @_serialized
    def get_permits_of(self, user_id):
        """Facade for PermitService.get_permits_of; serialized by the system lock."""
        return self._permit_service.get_permits_of(user_id)

    @_serialized
    def update_occupancy(self, zone_id, count, time):
        """Facade for ZoneService.update_occupancy; serialized by the system lock."""
        return self._zone_service.update_occupancy(zone_id, count, time)

    @_serialized
    def get_zone_info(self, zone_id):
        """Facade for ZoneService.get_zone_info; serialized by the system lock."""
        return self._zone_service.get_zone_info(zone_id)

    @_serialized
    def schedule_closure(self, staff_id, zone_id, reason, start, end):
        """Facade for ZoneService.schedule_closure; serialized by the system lock."""
        return self._zone_service.schedule_closure(staff_id, zone_id, reason, start, end)

    @_serialized
    def get_alternative_zones(self, category, closed_zone_id):
        """Facade for ZoneService.get_alternative_zones; serialized by the system lock."""
        return self._zone_service.get_alternative_zones(category, closed_zone_id)

    @_serialized
    def request_visitor_permit(self, host_id, visitor_name, plate, region, zone_id, start, end):
        """Facade for VisitorService.request_visitor_permit; serialized by the system lock."""
        return self._visitor_service.request_visitor_permit(host_id, visitor_name, plate, region, zone_id, start, end)

    @_serialized
    def review_visitor_request(self, admin_id, request_id, approve, reason=''):
        """Facade for VisitorService.review_visitor_request; serialized by the system lock."""
        return self._visitor_service.review_visitor_request(admin_id, request_id, approve, reason)

    @_serialized
    def retrieve_visitor_permit(self, host_id, request_id):
        """Facade for VisitorService.retrieve_visitor_permit; serialized by the system lock."""
        return self._visitor_service.retrieve_visitor_permit(host_id, request_id)

    @_serialized
    def get_visitor_requests(self, host_id=None, admin_id=None):
        """Facade for VisitorService.get_visitor_requests; serialized by the system lock."""
        return self._visitor_service.get_visitor_requests(host_id, admin_id)

    @_serialized
    def validate_entry(self, permit_id: int, plate: str, region: str, zone_id: str) -> Result:
        """Facade for GateService.validate_entry; serialized by the system lock."""
        return self._gate_service.validate_entry(permit_id, plate, region, zone_id)

    @_serialized
    def handle_entry_exception(self, officer_id, gate_id, allow, note=""):
        """Manual decision after a failed or denied gate check; saved in the error records (NFR5)."""
        result = self._gate_service.handle_entry_exception(officer_id, gate_id, allow, note)
        if result.ok:
            self._identity_service.log_error("Security officer", result.message)
        return result

    @_serialized
    def record_violation(self, officer_id, plate, region, rule_code, location, time, evidence_ref):
        """Facade for FineService.record_violation; serialized by the system lock."""
        return self._fine_service.record_violation(officer_id, plate, region, rule_code, location, time, evidence_ref)

    @_serialized
    def record_payment(self, admin_id, fine_id, ref):
        """Facade for FineService.record_payment; serialized by the system lock."""
        return self._fine_service.record_payment(admin_id, fine_id, ref)

    @_serialized
    def view_fines(self, driver_id):
        """Facade for FineService.view_fines; serialized by the system lock."""
        return self._fine_service.view_fines(driver_id)

    @_serialized
    def get_all_fines(self, admin_id):
        """Facade for FineService.get_all_fines; serialized by the system lock."""
        return self._fine_service.get_all_fines(admin_id)

    @_serialized
    def sign_in(self, user_id: str) -> Union[FacilitiesStaff, Administrator, ITStaff, SecurityOfficer, Driver]:
        """Facade for IdentityService.sign_in; serialized by the system lock."""
        return self._identity_service.sign_in(user_id)

    @_serialized
    def log_error(self, service: str, message: str):
        """Facade for IdentityService.log_error; serialized by the system lock."""
        return self._identity_service.log_error(service, message)

    @_serialized
    def view_error_logs(self, user_id: str) -> List[Union[Any, ErrorLog]]:
        """Facade for IdentityService.view_error_logs; serialized by the system lock."""
        return self._identity_service.view_error_logs(user_id)

    @_serialized
    def mark_occupancy_unavailable(self, staff_id, zone_id):
        """Marks a zone's occupancy as unavailable and records the outage in the error log (FR6, NFR5)."""
        result = self._zone_service.mark_occupancy_unavailable(staff_id, zone_id)
        if result.ok:
            self._identity_service.log_error("Occupancy service", f"Zone {zone_id} unavailable")
        return result

    @_serialized
    def active_closure_notices(self, driver_id):
        """Facade for ZoneService.active_closure_notices; serialized by the system lock."""
        return self._zone_service.active_closure_notices(driver_id)
