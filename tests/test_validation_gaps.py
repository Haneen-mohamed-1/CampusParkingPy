"""Tests for validation and guard branches that the acceptance tests do not reach.

Covers UC-05 exception flows (visitor request validation), term and permit-rule
validation (FR2), the Result returned by check_eligibility (FR3) and the guarded
PermitRequest state transitions (Phase 2 state diagram 14.1).
"""
from parking.models.enums import RequestStatus, UserCategory as C
from parking.models.permit import PermitRequest
from tests.test_acceptance import ParkingTestCase

START = "2026-10-05 09:00"
END = "2026-10-05 14:00"


class TestVisitorRequestValidation(ParkingTestCase):
    def visitor(self, host="D4", name="Laila", plate="XYZ-9", region="Egypt", zone="Z2", start=START, end=END):
        return self.sys.request_visitor_permit(host, name, plate, region, zone, start, end)

    def test_missing_details_rejected_and_nothing_saved(self):
        for kwargs in ({"name": ""}, {"plate": "  "}, {"region": ""}, {"zone": ""}):
            self.assertFalse(self.visitor(**kwargs).ok)
        self.assertEqual(self.data.visitor_requests, [])

    def test_end_before_or_equal_start_rejected(self):
        self.assertFalse(self.visitor(start=END, end=START).ok)
        self.assertFalse(self.visitor(start=START, end=START).ok)
        self.assertEqual(self.data.visitor_requests, [])

    def test_bad_time_format_and_unknown_zone_rejected(self):
        self.assertFalse(self.visitor(start="tomorrow").ok)
        self.assertFalse(self.visitor(zone="Z9").ok)
        self.assertEqual(self.data.visitor_requests, [])

    def test_unknown_host_rejected(self):
        self.assertFalse(self.visitor(host="nobody").ok)

    def test_review_unknown_request_and_wrong_role(self):
        req = self.visitor().id
        self.assertFalse(self.sys.review_visitor_request("A1", 999, True).ok)
        self.assertFalse(self.sys.review_visitor_request("D1", req, True).ok)
        self.assertEqual(self.data.permits, [])

    def test_rejected_request_cannot_be_approved_later(self):
        req = self.visitor().id
        self.assertFalse(self.sys.review_visitor_request("A1", req, False, "").ok)  # reason required
        self.assertTrue(self.sys.review_visitor_request("A1", req, False, "No space").ok)
        self.assertFalse(self.sys.review_visitor_request("A1", req, True).ok)
        self.assertEqual(self.data.permits, [])

    def test_retrieve_permit_states(self):
        req = self.visitor().id
        self.assertFalse(self.sys.retrieve_visitor_permit("D4", 999).ok)  # unknown
        self.assertFalse(self.sys.retrieve_visitor_permit("D4", req).ok)  # not approved yet
        self.assertFalse(self.sys.retrieve_visitor_permit("D1", req).ok)  # not the host
        self.sys.review_visitor_request("A1", req, False, "Full")
        rejected = self.sys.retrieve_visitor_permit("D4", req)
        self.assertFalse(rejected.ok)
        self.assertIn("Full", rejected.message)

    def test_visitor_request_lists_are_role_restricted(self):
        self.visitor()
        self.assertEqual(len(self.sys.get_visitor_requests(host_id="D4")), 1)
        self.assertEqual(self.sys.get_visitor_requests(host_id="D1"), [])
        self.assertEqual(self.sys.get_visitor_requests(host_id="nobody"), [])
        self.assertEqual(len(self.sys.get_visitor_requests(admin_id="A1")), 1)
        self.assertEqual(self.sys.get_visitor_requests(admin_id="D1"), [])


class TestTermValidation(ParkingTestCase):
    def test_only_admin_can_add_term(self):
        self.assertFalse(self.sys.add_term("D1", "T2", "Spring", "2027-02-01 00:00", "2027-06-01 00:00").ok)

    def test_blank_id_or_name_and_duplicate_id_rejected(self):
        self.assertFalse(self.sys.add_term("A1", "", "Spring", "2027-02-01 00:00", "2027-06-01 00:00").ok)
        self.assertFalse(self.sys.add_term("A1", "T2", " ", "2027-02-01 00:00", "2027-06-01 00:00").ok)
        self.assertFalse(self.sys.add_term("A1", "T1", "Again", "2027-02-01 00:00", "2027-06-01 00:00").ok)
        self.assertEqual(len(self.data.terms), 1)

    def test_bad_format_and_equal_or_reversed_dates_rejected(self):
        self.assertFalse(self.sys.add_term("A1", "T2", "S", "01/02/2027", "2027-06-01 00:00").ok)
        self.assertFalse(self.sys.add_term("A1", "T2", "S", "2027-02-01 00:00", "2027-02-01 00:00").ok)
        self.assertFalse(self.sys.add_term("A1", "T2", "S", "2027-06-01 00:00", "2027-02-01 00:00").ok)
        self.assertEqual(len(self.data.terms), 1)

    def test_valid_term_is_added(self):
        self.assertTrue(self.sys.add_term("A1", "T2", "Spring", "2027-02-01 00:00", "2027-06-01 00:00").ok)
        self.assertEqual(len(self.data.terms), 2)


class TestRuleValidation(ParkingTestCase):
    def test_guards_leave_rules_unchanged(self):
        before = [(r.limit) for r in self.data.rules]
        self.assertFalse(self.sys.configure_rule("D1", "Z1", C.STUDENT, "T1", 5).ok)   # not admin
        self.assertFalse(self.sys.configure_rule("A1", "Z9", C.STUDENT, "T1", 5).ok)   # unknown zone
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T9", 5).ok)   # unknown term
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STAFF, "T1", 5).ok)     # category not allowed
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", -1).ok)  # negative limit
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 2.5).ok)  # not a whole number
        self.assertEqual([r.limit for r in self.data.rules], before)

    def test_new_rule_is_created(self):
        count = len(self.data.rules)
        self.assertTrue(self.sys.configure_rule("A1", "Z3", C.VISITOR, "T1", 3).ok)
        self.assertEqual(len(self.data.rules), count + 1)

    def test_limit_cannot_go_below_approved_permits(self):
        for driver, plate in (("D1", "A"), ("D2", "B")):
            req = self.apply(driver, self.car(driver, plate))
            self.assertTrue(self.sys.approve_request("A1", req).ok)
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 1).ok)
        self.assertEqual(self.data.rules[0].limit, 2)

    def test_raising_limit_promotes_oldest_waiting_request(self):
        r1 = self.apply("D1", self.car("D1", "A"))
        r2 = self.apply("D2", self.car("D2", "B"))
        r3 = self.apply("D3", self.car("D3", "C"))  # limit 2 -> waitlisted
        self.assertEqual(self.status(r3), RequestStatus.WAITLISTED)
        self.assertTrue(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 3).ok)
        self.assertEqual(self.status(r3), RequestStatus.PENDING)
        self.assertEqual(self.status(r1), RequestStatus.PENDING)
        self.assertEqual(self.status(r2), RequestStatus.PENDING)


class TestSubmitRequestGuards(ParkingTestCase):
    def test_zone_term_and_rule_guards(self):
        v = self.car("D1", "A")
        self.assertFalse(self.sys.apply_for_permit("D1", v, "Z9", "T1").ok)   # unknown zone
        self.assertFalse(self.sys.apply_for_permit("D1", v, "Z2", "T1").ok)   # students not allowed in Z2
        self.assertFalse(self.sys.apply_for_permit("D1", v, "Z1", "T9").ok)   # unknown term
        self.assertFalse(self.sys.apply_for_permit("A1", v, "Z1", "T1").ok)   # admin is not a driver
        self.sys.add_term("A1", "T2", "Spring", "2027-02-01 00:00", "2027-06-01 00:00")
        self.assertFalse(self.sys.apply_for_permit("D1", v, "Z1", "T2").ok)   # no limit set for T2
        self.assertEqual(self.data.requests, [])


class TestEligibilityAndTransitions(ParkingTestCase):
    def test_check_eligibility_returns_result(self):
        req = self.apply("D1", self.car("D1", "A"))
        ok = self.sys.check_eligibility(req)
        self.assertTrue(ok.ok)
        self.assertTrue(ok.message.startswith("Eligible"))
        unknown = self.sys.check_eligibility(999)
        self.assertFalse(unknown.ok)

    def test_not_eligible_when_vehicle_owner_changed(self):
        req = self.apply("D1", self.car("D1", "A"))
        self.data.vehicles[0]._owner_id = "D2"  # simulate corrupted data
        result = self.sys.check_eligibility(req)
        self.assertFalse(result.ok)
        self.assertFalse(self.sys.approve_request("A1", req).ok)
        self.assertEqual(self.data.permits, [])

    def test_request_state_transitions_are_guarded(self):
        request = PermitRequest(1, "D1", 1, "Z1", "T1", "2026-10-01 10:00:00")
        request.set_status(RequestStatus.WAITLISTED)
        request.set_status(RequestStatus.PENDING)
        with self.assertRaises(ValueError):
            request.set_status(RequestStatus.APPROVED)  # must go through approve()
        request.approve(7)
        self.assertEqual(request.status, RequestStatus.APPROVED)
        for action in (lambda: request.approve(8), lambda: request.reject("x"),
                       lambda: request.set_status(RequestStatus.PENDING)):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(request.permit_id, 7)

    def test_waitlisted_request_cannot_be_approved_or_rejected_directly(self):
        self.apply("D1", self.car("D1", "A"))
        self.apply("D2", self.car("D2", "B"))
        waiting = self.apply("D3", self.car("D3", "C"))
        self.assertFalse(self.sys.approve_request("A1", waiting).ok)
        self.assertFalse(self.sys.reject_request("A1", waiting, "no").ok)
        self.assertEqual(self.status(waiting), RequestStatus.WAITLISTED)


class TestPhase2MethodNames(ParkingTestCase):
    """The methods that Phase 2 section 11 names on the class diagram."""

    def test_term_contains_is_exclusive_at_the_end(self):
        term = self.data.terms[0]
        self.assertTrue(term.contains("2026-09-01 00:00"))
        self.assertFalse(term.contains("2026-08-31 23:59"))
        self.assertFalse(term.contains("2027-01-31 00:00"))

    def test_zone_data_status_and_is_open(self):
        zone = self.data.zones[0]
        self.assertEqual(zone.get_data_status("2026-10-01 10:00:00"), "Unavailable")
        zone.update_occupancy(60, "2026-10-01 10:00:00")
        self.assertEqual(zone.get_data_status("2026-10-01 10:00:30"), "Current")
        self.assertEqual(zone.get_data_status("2026-10-01 10:00:31"), "Out of date")
        self.assertTrue(self.sys.schedule_closure("F1", "Z1", "Repairs", "2026-10-01 08:00", "2026-10-01 12:00").ok)
        self.assertFalse(zone.is_open("2026-10-01 09:00:00", self.data.closures))
        self.assertTrue(zone.is_open("2026-10-01 12:00:00", self.data.closures))

    def test_closure_validate_and_error_log_record(self):
        from parking.models.error_log import ErrorLog
        from parking.models.zone import ZoneClosure
        self.assertTrue(ZoneClosure(1, "Z1", "Repairs", "2026-10-01 08:00", "2026-10-01 12:00").validate())
        self.assertFalse(ZoneClosure(1, "Z1", "Repairs", "2026-10-01 12:00", "2026-10-01 08:00").validate())
        self.assertFalse(ZoneClosure(1, "Z1", " ", "2026-10-01 08:00", "2026-10-01 12:00").validate())
        log = ErrorLog.record(1, "Gate", "2026-10-01 10:00:00", "timeout")
        self.assertEqual((log.service_name, log.message), ("Gate", "timeout"))

    def test_renamed_workflow_methods_exist_on_the_facade(self):
        for name in ("apply_for_permit", "request_visitor_permit", "view_fines", "view_error_logs"):
            self.assertTrue(callable(getattr(self.sys, name)), name)


class TestPhase2Behaviours(ParkingTestCase):
    """Behaviour that the Phase 2 diagrams specify and the first suite did not check."""

    def test_expired_permit_cannot_be_cancelled_and_frees_no_place(self):
        # sequence 12.3: cancel only applies to an Upcoming or Valid permit
        permit = self.sys.approve_request("A1", self.apply("D1", self.car("D1", "A"))).id
        self.apply("D2", self.car("D2", "B"))
        waiting = self.apply("D3", self.car("D3", "C"))
        self.clock.set("2027-02-05 10:00:00")  # after the term ended
        result = self.sys.cancel_permit("D1", permit, True)
        self.assertFalse(result.ok)
        self.assertEqual(self.status(waiting), RequestStatus.WAITLISTED)
        self.assertFalse(self.sys.find_permit(permit).is_cancelled())

    def test_upcoming_permit_can_still_be_cancelled(self):
        self.clock.set("2026-08-01 10:00:00")  # before the term starts: Upcoming
        permit = self.sys.approve_request("A1", self.apply("D1", self.car("D1", "A"))).id
        self.assertTrue(self.sys.cancel_permit("D1", permit, True).ok)

    def test_register_vehicle_names_the_missing_fields(self):
        result = self.sys.register_vehicle("D1", "", "Egypt", " ")
        self.assertFalse(result.ok)
        self.assertIn("plate", result.message)
        self.assertIn("type", result.message)
        self.assertNotIn("region", result.message)
        self.assertEqual(self.data.vehicles, [])

    def test_handle_entry_exception_only_for_security_and_is_logged(self):
        self.assertFalse(self.sys.handle_entry_exception("D1", "G-Z1", True, "x").ok)
        self.assertFalse(self.sys.handle_entry_exception("S1", " ", True, "x").ok)
        self.assertEqual(self.data.error_logs, [])
        allowed = self.sys.handle_entry_exception("S1", "G-Z1", True, "valid ID shown")
        denied = self.sys.handle_entry_exception("S1", "G-Z1", False)
        self.assertTrue(allowed.ok and denied.ok)
        self.assertIn("allowed in by hand", allowed.message)
        self.assertIn("kept out", denied.message)
        self.assertEqual(len(self.sys.view_error_logs("I1")), 2)
