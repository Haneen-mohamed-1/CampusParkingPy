"""Additional boundary, ownership, concurrency and state-transition tests."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from parking.controllers.gate_controller import GateController
from parking.models.enums import FineStatus, PermitStatus, RequestStatus, UserCategory as C
from parking.models.user import Administrator
from tests.test_acceptance import ParkingTestCase


class TestVehicleValidation(ParkingTestCase):
    def test_plate_and_region_case_and_whitespace_do_not_allow_duplicate(self):
        self.assertTrue(self.sys.register_vehicle("D1", " abc-123 ", " Egypt ", " Car ").ok)
        self.assertFalse(self.sys.register_vehicle("D2", "ABC-123", "egypt", "Car").ok)
        self.assertEqual(len(self.data.vehicles), 1)

    def test_same_plate_in_different_region_is_allowed(self):
        self.car("D1", "ABC-123")
        self.assertTrue(self.sys.register_vehicle("D2", "ABC-123", "UAE", "Car").ok)

    def test_invalid_field_type_and_unauthorized_registration_no_change(self):
        before = dict(self.data.next_ids)
        for user, plate in [("D1", None), ("D1", 123), ("A1", "ABC"), ("missing", "ABC")]:
            self.assertFalse(self.sys.register_vehicle(user, plate, "Egypt", "Car").ok)
        self.assertEqual(self.data.vehicles, [])
        self.assertEqual(self.data.next_ids, before)


class TestPermitRules(ParkingTestCase):
    def test_bad_terms_and_boolean_limits_leave_existing_data_unchanged(self):
        self.assertFalse(self.sys.add_term("A1", "T2", "Bad", "2026-02-30 00:00", "2026-03-01 00:00").ok)
        self.assertFalse(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", True).ok)
        self.assertEqual(len(self.data.terms), 1)
        self.assertEqual(self.data.rules[0].limit, 2)

    def test_wrong_role_cannot_review_requests(self):
        req = self.apply("D1", self.car("D1", "A"))
        self.assertEqual(self.sys.get_pending_requests("D1"), [])
        self.assertEqual(len(self.sys.get_pending_requests("A1")), 1)
        self.assertFalse(self.sys.approve_request("S1", req).ok)
        self.assertFalse(self.sys.reject_request("D1", req, "No").ok)
        self.assertEqual(self.status(req), RequestStatus.PENDING)
        self.assertEqual(self.data.permits, [])

    def test_reject_promotes_oldest_waiter(self):
        first = self.apply("D1", self.car("D1", "A"))
        self.apply("D2", self.car("D2", "B"))
        oldest = self.apply("D3", self.car("D3", "C"))
        later = self.apply("D3", self.car("D3", "D"))
        self.assertTrue(self.sys.reject_request("A1", first, "Demo rejection").ok)
        self.assertEqual(self.status(oldest), RequestStatus.PENDING)
        self.assertEqual(self.status(later), RequestStatus.WAITLISTED)

    def test_limit_increase_promotes_waiters_in_order(self):
        self.apply("D1", self.car("D1", "A"))
        self.apply("D2", self.car("D2", "B"))
        oldest = self.apply("D3", self.car("D3", "C"))
        later = self.apply("D3", self.car("D3", "D"))
        self.assertTrue(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 3).ok)
        self.assertEqual(self.status(oldest), RequestStatus.PENDING)
        self.assertEqual(self.sys.get_waiting_position(later, "D3"), 1)

    def test_waiting_position_hidden_from_other_driver(self):
        self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 0)
        req = self.apply("D1", self.car("D1", "A"))
        self.assertEqual(self.sys.get_waiting_position(req, "D1"), 1)
        self.assertEqual(self.sys.get_waiting_position(req, "D2"), 0)
        self.assertEqual(self.sys.get_requests_of("D2"), [])

    def test_nonowner_cannot_cancel_or_release_capacity(self):
        req = self.apply("D1", self.car("D1", "A"))
        permit = self.sys.approve_request("A1", req).id
        self.assertFalse(self.sys.cancel_permit("D2", permit, True).ok)
        self.assertFalse(self.sys.cancel_permit("D1", permit, "yes").ok)
        self.assertFalse(self.sys.find_permit(permit).is_cancelled())

    def test_same_vehicle_can_reapply_after_cancel(self):
        vehicle = self.car("D1", "A")
        req = self.apply("D1", vehicle)
        permit = self.sys.approve_request("A1", req).id
        self.assertFalse(self.sys.apply_for_permit("D1", vehicle, "Z3", "T1").ok)
        self.assertTrue(self.sys.cancel_permit("D1", permit, True).ok)
        self.assertTrue(self.sys.apply_for_permit("D1", vehicle, "Z1", "T1").ok)

    def test_permit_state_boundaries(self):
        permit_id = self.sys.approve_request("A1", self.apply("D1", self.car("D1", "A"))).id
        p = self.sys.find_permit(permit_id)
        self.assertEqual(p.get_state("2026-08-31 23:59:59"), PermitStatus.UPCOMING)
        self.assertEqual(p.get_state("2026-09-01 00:00:00"), PermitStatus.VALID)
        self.assertEqual(p.get_state("2027-01-31 00:00:00"), PermitStatus.EXPIRED)
        self.sys.cancel_permit("D1", permit_id, True)
        self.assertEqual(p.get_state(self.sys.now()), PermitStatus.CANCELLED)


class TestConcurrentApproval(ParkingTestCase):
    def approve_together(self, first, second):
        self.data.users.append(Administrator("A2", "Second Admin", "a2@example.test", "Office"))
        barrier = Barrier(2)

        def approve(admin, request):
            barrier.wait(timeout=5)
            return self.sys.approve_request(admin, request)

        with ThreadPoolExecutor(max_workers=2) as executor:
            a = executor.submit(approve, "A1", first)
            b = executor.submit(approve, "A2", second)
            return a.result(timeout=5), b.result(timeout=5)

    def test_two_admins_same_request_one_permit(self):
        req = self.apply("D1", self.car("D1", "A"))
        a, b = self.approve_together(req, req)
        self.assertTrue(a.ok and b.ok)
        self.assertEqual(a.id, b.id)
        self.assertEqual(len(self.data.permits), 1)

    def test_two_admins_one_remaining_place_only_one_approval(self):
        first = self.apply("D1", self.car("D1", "A"))
        second = self.apply("D2", self.car("D2", "B"))
        # Existing pending requests are retained after reducing the limit.
        self.assertTrue(self.sys.configure_rule("A1", "Z1", C.STUDENT, "T1", 1).ok)
        results = self.approve_together(first, second)
        self.assertEqual(sum(x.ok for x in results), 1)
        self.assertEqual(len(self.data.permits), 1)
        self.assertEqual(sum(r.status == RequestStatus.PENDING for r in self.data.requests), 1)


class TestZoneAndGate(ParkingTestCase):
    def test_exact_30_second_boundary(self):
        self.sys.update_occupancy("Z1", 60, self.sys.now())
        self.clock.set("2026-10-01 10:00:30")
        self.assertEqual(self.sys.get_zone_info("Z1").status, "Open")
        self.clock.set("2026-10-01 10:00:31")
        self.assertEqual(self.sys.get_zone_info("Z1").status, "Out of date")

    def test_invalid_counts_and_future_updates_do_not_change_zone(self):
        self.assertTrue(self.sys.update_occupancy("Z1", 60, self.sys.now()).ok)
        self.clock.set("2026-10-01 10:00:10")
        for count in (None, 1.5, True, -1, 101):
            self.assertFalse(self.sys.update_occupancy("Z1", count, self.sys.now()).ok)
        self.assertFalse(self.sys.update_occupancy("Z1", 50, "2026-10-01 10:01:00").ok)
        self.assertEqual(self.sys.get_zone_info("Z1").available, 40)

    def test_outage_and_recovery_authorized_it_only(self):
        self.sys.update_occupancy("Z1", 60, self.sys.now())
        self.assertFalse(self.sys.mark_occupancy_unavailable("D1", "Z1").ok)
        self.assertTrue(self.sys.mark_occupancy_unavailable("I1", "Z1").ok)
        self.assertEqual(self.sys.get_zone_info("Z1").status, "Unavailable")
        self.assertEqual(len(self.sys.view_error_logs("I1")), 1)
        self.assertTrue(self.sys.update_occupancy("Z1", 50, self.sys.now()).ok)
        self.assertEqual(self.sys.get_zone_info("Z1").available, 50)

    def test_closure_notices_and_exit_during_closure(self):
        req = self.apply("D1", self.car("D1", "A"))
        permit = self.sys.approve_request("A1", req).id
        start, end = "2026-10-01 10:01", "2026-10-01 11:00"
        self.assertFalse(self.sys.schedule_closure("D1", "Z1", "Work", start, end).ok)
        self.assertTrue(self.sys.schedule_closure("F1", "Z1", "Work", start, end).ok)
        self.assertEqual(self.sys.active_closure_notices("D1"), [])
        self.clock.set(start)
        self.assertIn("Work", self.sys.active_closure_notices("D1")[0][1])
        self.assertEqual(self.sys.active_closure_notices("D4"), [])
        gate = GateController("G1", "Z1", self.sys)
        self.assertFalse(gate.check_entry(permit, "A", "Egypt").ok)
        self.assertTrue(gate.check_exit().ok)
        self.assertEqual(gate.times_opened, 0)
        self.clock.set(end)
        self.assertEqual(self.sys.active_closure_notices("D1"), [])
        self.assertTrue(gate.check_entry(permit, "a", "egypt").ok)

    def test_cancelled_permit_and_wrong_zone_deny_entry(self):
        permit = self.sys.approve_request("A1", self.apply("D1", self.car("D1", "A"))).id
        wrong = GateController("G3", "Z3", self.sys)
        self.assertFalse(wrong.check_entry(permit, "A", "Egypt").ok)
        self.sys.cancel_permit("D1", permit, True)
        gate = GateController("G1", "Z1", self.sys)
        self.assertFalse(gate.check_entry(permit, "A", "Egypt").ok)
        self.assertEqual(gate.times_opened, 0)

    def test_gate_online_recovery(self):
        permit = self.sys.approve_request("A1", self.apply("D1", self.car("D1", "A"))).id
        gate = GateController("G1", "Z1", self.sys)
        gate.set_online(False)
        self.assertFalse(gate.check_entry(permit, "A", "Egypt").ok)
        gate.set_online(True)
        self.assertTrue(gate.check_entry(permit, "A", "Egypt").ok)
        self.assertEqual(gate.times_opened, 1)


class TestVisitorAndFine(ParkingTestCase):
    def visitor(self):
        return self.sys.request_visitor_permit("D4", "Laila", "V-1", "Egypt", "Z2",
                                               "2026-10-05 09:00", "2026-10-05 12:00").id

    def test_visitor_approval_rechecks_new_closure(self):
        req = self.visitor()
        self.sys.schedule_closure("F1", "Z2", "Work", "2026-10-05 08:00", "2026-10-05 10:00")
        result = self.sys.review_visitor_request("A1", req, True)
        self.assertFalse(result.ok)
        self.assertIn("closure", result.message)
        self.assertEqual(self.data.visitor_requests[0].status, RequestStatus.PENDING)
        self.assertEqual(self.data.permits, [])

    def test_visitor_access_privacy_and_requires_admin_for_all(self):
        req = self.visitor()
        self.assertEqual(self.sys.get_visitor_requests(admin_id="D1"), [])
        self.assertEqual(self.sys.get_visitor_requests("D1"), [])
        self.assertEqual(len(self.sys.get_visitor_requests(admin_id="A1")), 1)
        self.assertFalse(self.sys.review_visitor_request("D1", req, True).ok)
        self.assertTrue(self.sys.review_visitor_request("A1", req, True).ok)
        self.assertFalse(self.sys.retrieve_visitor_permit("D1", req).ok)

    def test_rejection_requires_reason_and_is_visible_to_host(self):
        req = self.visitor()
        self.assertFalse(self.sys.review_visitor_request("A1", req, False, " ").ok)
        self.assertTrue(self.sys.review_visitor_request("A1", req, False, "Not eligible").ok)
        self.assertIn("Not eligible", self.sys.retrieve_visitor_permit("D4", req).message)

    def test_temporary_permit_uses_visit_window(self):
        req = self.visitor()
        permit = self.sys.review_visitor_request("A1", req, True).id
        gate = GateController("G2", "Z2", self.sys)
        self.clock.set("2026-10-05 08:59")
        self.assertFalse(gate.check_entry(permit, "V-1", "Egypt").ok)
        self.clock.set("2026-10-05 09:00")
        self.assertTrue(gate.check_entry(permit, "V-1", "Egypt").ok)
        self.clock.set("2026-10-05 12:00")
        self.assertFalse(gate.check_entry(permit, "V-1", "Egypt").ok)

    def test_phase2_R05_violation_amount_from_rule_and_access_control(self):
        self.car("D1", "ABC")
        args = ("ABC", "Egypt", "R05", "Z1", self.sys.now(), "IMG-1")
        self.assertFalse(self.sys.record_violation("D1", *args).ok)
        self.assertTrue(self.sys.record_violation("S1", *args).ok)
        fine = self.data.fines[0]
        self.assertEqual(fine.amount, self.data.fine_amounts["R05"])
        self.assertEqual(fine.status, FineStatus.UNPAID)
        self.assertFalse(self.sys.record_payment("S1", fine.id, "BANK").ok)
        self.assertEqual(self.sys.get_all_fines("D1"), [])
        self.assertEqual(self.sys.view_fines("D2"), [])
