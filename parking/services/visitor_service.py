"""FR8: visitor requests and temporary permits."""
from parking.models.enums import RequestStatus, UserCategory
from parking.models.permit import TemporaryPermit
from parking.models.visitor_request import VisitorRequest
from parking.utils import date_time
from parking.utils.result import Result
from parking.services.base import ServiceBase, is_blank


class VisitorService(ServiceBase):
    """FR8: visitor requests and temporary permits."""

    def request_visitor_permit(self, host_id, visitor_name, plate, region, zone_id, start, end):
        if self.find_user(host_id) is None:
            return Result.fail("Only a signed-in university member can host a visitor")
        if is_blank(visitor_name) or is_blank(plate) or is_blank(region) or is_blank(zone_id):
            return Result.fail("Visitor name, plate, region and zone are all required")
        if not date_time.is_valid(start) or not date_time.is_valid(end):
            return Result.fail("Times must look like YYYY-MM-DD HH:MM")
        if not date_time.before(start, end):
            return Result.fail("The visit end must be after the start")
        zone = self._find_zone(zone_id)
        if zone is None:
            return Result.fail("Unknown zone")
        if not zone.allows_category(UserCategory.VISITOR):
            return Result.fail("This zone does not accept visitors")
        for c in self._data.closures:
            if c.zone_id == zone_id and c.overlaps(start, end):
                return Result.fail(f"The visit overlaps a closure ({c.reason}, {c.start} to {c.end})")

        request_id = self._data.new_id("visitor")
        visitor_request = VisitorRequest(request_id, host_id, visitor_name.strip(), plate.strip().upper(),
                                         region.strip(), zone_id, start, end)
        if not visitor_request.validate():
            return Result.fail("The visitor request details are not valid")
        self._data.visitor_requests.append(visitor_request)
        return Result.success(f"Visitor request #{request_id} is Pending review", request_id)

    def review_visitor_request(self, admin_id, request_id, approve, reason=""):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can review visitor requests")
        vr = next((x for x in self._data.visitor_requests if x.id == request_id), None)
        if vr is None:
            return Result.fail("Unknown visitor request")

        if approve and vr.status == RequestStatus.APPROVED:  # no duplicate permit
            return Result.success(f"Already approved, permit #{vr.permit_id}", vr.permit_id)
        if vr.status != RequestStatus.PENDING:
            return Result.fail("Only a Pending request can be reviewed")

        if not approve:
            if is_blank(reason):
                return Result.fail("A rejection needs a reason")
            vr.reject(reason)
            return Result.success("Visitor request rejected")

        # A closure may have been scheduled AFTER submission (UC-05).
        zone = self._find_zone(vr.zone_id)
        if not zone or not zone.allows_category(UserCategory.VISITOR):
            return Result.fail("This zone no longer accepts visitors")
        for closure in self._data.closures:
            if closure.zone_id == vr.zone_id and closure.overlaps(vr.visit_start, vr.visit_end):
                return Result.fail(f"Visit overlaps a closure ({closure.reason}, {closure.start} to {closure.end})")
        permit_id = self._data.new_id("permit")
        self._data.permits.append(TemporaryPermit(permit_id, vr.host_id, vr.zone_id, vr.plate, vr.region,
                                                  vr.visit_start, vr.visit_end, vr.visitor_name))
        vr.approve(permit_id)
        return Result.success(f"Visitor request approved, temporary permit #{permit_id}", permit_id)

    def retrieve_visitor_permit(self, host_id, request_id):
        vr = next((x for x in self._data.visitor_requests if x.id == request_id), None)
        if vr is None:
            return Result.fail("Unknown visitor request")
        if vr.host_id != host_id:
            return Result.fail("This is not your visitor request")
        if vr.status == RequestStatus.REJECTED:
            return Result.fail("Rejected: " + vr.rejection_reason)
        if vr.status != RequestStatus.APPROVED:
            return Result.fail("Not approved yet")
        permit = self.find_permit(vr.permit_id)
        if not isinstance(permit, TemporaryPermit):
            return Result.fail("Permit not found")
        return Result.success(permit.get_share_details(), permit.id)

    def get_visitor_requests(self, host_id=None, admin_id=None):
        if host_id is None:
            return list(self._data.visitor_requests) if self._has_role(admin_id, "Administrator") else []
        if self.find_user(host_id) is None:
            return []
        return [vr for vr in self._data.visitor_requests if vr.host_id == host_id]
