"""FR2–FR5: terms, limits, requests, FIFO waiting list and cancellation."""
from parking.models.enums import PermitStatus, RequestStatus
from parking.models.permit import Permit, PermitRequest
from parking.models.permit_rule import PermitRule, Term
from parking.utils import date_time
from parking.utils.result import Result
from parking.services.base import ServiceBase, is_blank


class PermitService(ServiceBase):
    """FR2–FR5: terms, limits, requests, FIFO waiting list and cancellation."""

    def _same_rule(self, request, rule):
        driver = self.find_user(request.driver_id)
        return driver is not None and rule.same_as(request.zone_id, driver.category, request.term_id)

    def _count_approved(self, rule):
        count = 0
        for r in self._data.requests:
            if r.status == RequestStatus.APPROVED and self._same_rule(r, rule):
                permit = self.find_permit(r.permit_id)
                if permit and not permit.is_cancelled():  # a cancelled permit frees its place
                    count += 1
        return count

    def _count_pending(self, rule):
        return sum(1 for r in self._data.requests if r.status == RequestStatus.PENDING and self._same_rule(r, rule))

    def _process_waiting_list(self, rule) -> None:
        """FR4: move the oldest waiting requests to Pending, but only as many as
        there are free places after counting approved AND pending requests."""
        free = rule.limit - self._count_approved(rule) - self._count_pending(rule)
        if free <= 0:
            return
        for request_id in rule.waiting_list.promote(free):
            request = self._find_request(request_id)
            if request:
                request.set_status(RequestStatus.PENDING)

    def add_term(self, admin_id, term_id, name, start, end):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can add terms")
        if is_blank(term_id) or is_blank(name):
            return Result.fail("Term ID and name are required")
        if self._find_term(term_id):
            return Result.fail("A term with this ID already exists")
        if not date_time.is_valid(start) or not date_time.is_valid(end):
            return Result.fail("Dates must look like YYYY-MM-DD HH:MM")
        if not date_time.before(start, end):
            return Result.fail("The end date must be after the start date")
        self._data.terms.append(Term(term_id, name, start, end))
        return Result.success(f"Term {term_id} added")

    def configure_rule(self, admin_id, zone_id, category, term_id, limit):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can change permit settings")
        zone = self._find_zone(zone_id)
        if zone is None:
            return Result.fail("Unknown zone")
        if self._find_term(term_id) is None:
            return Result.fail("Unknown term")
        if not zone.allows_category(category):
            return Result.fail("This category is not allowed in this zone")
        if type(limit) is not int or limit < 0:
            return Result.fail("The limit must be a whole number, zero or more")

        rule = self._find_rule(zone_id, category, term_id)
        if rule is None:
            self._data.rules.append(PermitRule(zone_id, category, term_id, limit))
            return Result.success("Permit rule created")
        approved = self._count_approved(rule)
        if limit < approved:
            return Result.fail(f"The limit can't be below the {approved} permits already approved")

        increased = limit > rule.limit
        rule.set_limit(limit)
        if increased:
            self._process_waiting_list(rule)  # a limit increase lets waiting requests move up
        return Result.success(f"Permit limit set to {limit}")

    def apply_for_permit(self, driver_id, vehicle_id, zone_id, term_id):
        driver = self.find_user(driver_id)
        if driver is None or not driver.can_drive():
            return Result.fail("Only a signed-in driver can apply for a permit")
        vehicle = self._find_vehicle(vehicle_id)
        if vehicle is None or vehicle.owner_id != driver_id:
            return Result.fail("You can only apply for your own vehicle")
        zone = self._find_zone(zone_id)
        if zone is None:
            return Result.fail("Unknown zone")
        if not zone.allows_category(driver.category):
            return Result.fail(f"Your category ({driver.category.value}) is not allowed in this zone")
        if self._find_term(term_id) is None:
            return Result.fail("This term is not configured")
        rule = self._find_rule(zone_id, driver.category, term_id)
        if rule is None:
            return Result.fail("No permit limit is set for this zone and term yet")

        # no duplicate undecided request, and no second approved permit for the same vehicle and term
        for r in self._data.requests:
            if r.vehicle_id != vehicle_id or r.term_id != term_id:
                continue
            if r.is_undecided():
                return Result.fail("This vehicle already has an undecided request for this term")
            if r.status == RequestStatus.APPROVED:
                permit = self.find_permit(r.permit_id)
                if permit and not permit.is_cancelled():
                    return Result.fail("This vehicle already has an approved permit for this term")

        used = self._count_approved(rule) + self._count_pending(rule)
        request_id = self._data.new_id("request")
        request = PermitRequest(request_id, driver_id, vehicle_id, zone_id, term_id, self._clock.now())
        self._data.requests.append(request)

        if rule.has_room(used) and not rule.waiting_list.has_waiting():
            request.set_status(RequestStatus.PENDING)
            return Result.success(f"Request #{request_id} is Pending review", request_id)

        request.set_status(RequestStatus.WAITLISTED)
        rule.waiting_list.add(request_id)
        position = rule.waiting_list.get_position(request_id)
        return Result.success(f"Limit reached: request #{request_id} is Waitlisted, position {position}", request_id)

    def check_eligibility(self, request_id) -> Result:
        """Shown to the admin before approving (FR3). ok=True means the request can be approved."""
        r = self._find_request(request_id)
        if r is None:
            return Result.fail("Unknown request")
        driver = self.find_user(r.driver_id)
        vehicle = self._find_vehicle(r.vehicle_id)
        zone = self._find_zone(r.zone_id)
        rule = self._find_rule(r.zone_id, driver.category, r.term_id) if driver else None
        if not (driver and driver.can_drive() and vehicle and zone and rule and self._find_term(r.term_id)):
            return Result.fail("NOT eligible: missing driver, vehicle, zone, term or rule")
        if vehicle.owner_id != driver.id:
            return Result.fail("NOT eligible: vehicle is not the driver's")
        if not zone.allows_category(driver.category):
            return Result.fail("NOT eligible: category not allowed in zone")
        return Result.success(f"Eligible: {driver.category.value} in {zone.name}, approved "
                              f"{self._count_approved(rule)} of limit {rule.limit}")

    def approve_request(self, admin_id, request_id):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can approve requests")
        r = self._find_request(request_id)
        if r is None:
            return Result.fail("Unknown request")

        # repeating the approval must not create another permit
        if r.status == RequestStatus.APPROVED:
            return Result.success(f"Already approved, permit #{r.permit_id}", r.permit_id)
        if r.status != RequestStatus.PENDING:
            return Result.fail("Only a Pending request can be approved")

        # recheck eligibility and the limit right before issuing the permit
        eligibility = self.check_eligibility(request_id)
        if not eligibility.ok:
            return Result.fail(eligibility.message)
        rule = self._rule_for_request(r)
        if self._count_approved(rule) >= rule.limit:
            return Result.fail("Permit limit reached, can't approve now")

        vehicle = self._find_vehicle(r.vehicle_id)
        term = self._find_term(r.term_id)
        permit_id = self._data.new_id("permit")
        self._data.permits.append(Permit(permit_id, r.driver_id, r.zone_id, vehicle.plate, vehicle.region,
                                         term.start, term.end))
        r.approve(permit_id)
        return Result.success(f"Request approved, permit #{permit_id} issued", permit_id)

    def reject_request(self, admin_id, request_id, reason):
        if not self._has_role(admin_id, "Administrator"):
            return Result.fail("Only an administrator can reject requests")
        r = self._find_request(request_id)
        if r is None:
            return Result.fail("Unknown request")
        if r.status != RequestStatus.PENDING:
            return Result.fail("Only a Pending request can be rejected")
        if is_blank(reason):
            return Result.fail("A rejection needs a reason")

        r.reject(reason)
        rule = self._rule_for_request(r)
        if rule:
            self._process_waiting_list(rule)  # a place is free again
        return Result.success(f"Request #{request_id} rejected")

    def get_waiting_position(self, request_id, driver_id=None):
        """The UI supplies the authenticated owner; omitted only for internal lookup."""
        request = self._find_request(request_id)
        if request is None or (driver_id is not None and request.driver_id != driver_id):
            return 0
        for rule in self._data.rules:
            position = rule.waiting_list.get_position(request_id)
            if position > 0:
                return position
        return 0

    def get_requests_of(self, driver_id):
        return [r for r in self._data.requests if r.driver_id == driver_id]

    def get_pending_requests(self, admin_id):
        if not self._has_role(admin_id, "Administrator"):
            return []
        return [r for r in self._data.requests if r.status == RequestStatus.PENDING]

    def cancel_permit(self, user_id, permit_id, confirmed):
        permit = self.find_permit(permit_id)
        if self.find_user(user_id) is None or permit is None or permit.owner_id != user_id:
            return Result.fail("You can only cancel your own permit")
        if confirmed is not True:
            return Result.fail("Cancellation not confirmed, nothing changed")
        if permit.get_state(self._clock.now()) == PermitStatus.EXPIRED:
            return Result.fail("This permit has already expired, nothing changed")
        if not permit.cancel():
            return Result.fail("This permit is already cancelled, nothing changed")

        # find the request behind this permit and let the waiting list move
        for r in self._data.requests:
            if r.permit_id == permit_id and r.status == RequestStatus.APPROVED:
                rule = self._rule_for_request(r)
                if rule:
                    self._process_waiting_list(rule)
                break
        return Result.success(f"Permit #{permit_id} cancelled")

    def get_permits_of(self, user_id):
        return [p for p in self._data.permits if p.owner_id == user_id]
