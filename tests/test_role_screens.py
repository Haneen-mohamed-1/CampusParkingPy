"""Console tests for the role screens (driver, administrator, security, facilities, IT).

They drive the real menus with scripted keyboard input, so they also prove that the
screen mixins in parking/controllers/screens/ are wired into AppController correctly.
"""
from io import StringIO

from parking.controllers.app_controller import AppController
from parking.models.enums import FineStatus, RequestStatus, UserCategory
from parking.storage.data_store import MemoryDataStore
from parking.views.console_view import ConsoleView
from tests.test_acceptance import ParkingTestCase


class TestRoleScreens(ParkingTestCase):
    def run_console(self, inputs: str) -> str:
        output = StringIO()
        AppController(self.sys, MemoryDataStore(), ConsoleView(StringIO(inputs), output)).run()
        return output.getvalue()

    # ---------------- driver ----------------
    def test_driver_applies_views_requests_and_cancels_permit(self):
        out = self.run_console("D1\n1\nABC-1\nEgypt\nCar\n2\n1\nZ1\nT1\n3\n0\n0\n")
        self.assertIn("Request #", out)
        self.assertEqual(len(self.data.requests), 1)
        self.sys.approve_request("A1", self.data.requests[0].id)
        out = self.run_console(f"D1\n4\ny\n{self.data.permits[0].id}\ny\n0\n0\n")
        self.assertIn("Permit", out)
        self.assertTrue(self.data.permits[0].is_cancelled())

    def test_driver_apply_without_vehicle_is_refused(self):
        self.assertIn("Register a vehicle first", self.run_console("D1\n2\n0\n0\n"))

    def test_driver_sees_fines_and_parking_information(self):
        self.sys.record_violation("S1", "ABC", "Egypt", "R05", "Z1", self.sys.now(), "IMG-1")
        self.car("D1", "ABC")
        out = self.run_console("D1\n5\n8\n0\n0\n")
        self.assertIn("Parking information", out)
        self.assertIn("My fines", out)

    # ---------------- administrator ----------------
    def test_admin_rejects_request_with_reason(self):
        req = self.apply("D1", self.car("D1", "A"))
        self.run_console(f"A1\n1\n{req}\nn\nIncomplete documents\n0\n0\n")
        self.assertEqual(self.status(req), RequestStatus.REJECTED)

    def test_admin_adds_term_and_sets_limit_through_menu(self):
        self.run_console("A1\n2\n1\nT2\nSpring 2027\n2027-02-01 00:00\n2027-06-30 00:00\n0\n0\n")
        self.assertTrue(any(t.id == "T2" for t in self.data.terms))
        out = self.run_console("A1\n2\n2\nZ1\nstudent\nT1\n5\n0\n0\n")
        rule = next(r for r in self.data.rules
                    if r.zone_id == "Z1" and r.category == UserCategory.STUDENT and r.term_id == "T1")
        self.assertEqual(rule.limit, 5)
        self.assertIn("Permit settings", out)

    def test_admin_unknown_category_is_rejected(self):
        self.assertIn("Unknown category", self.run_console("A1\n2\n2\nZ1\nalien\nT1\n5\n0\n0\n"))

    def test_admin_reviews_visitor_request_approve_and_reject(self):
        first = self.sys.request_visitor_permit("D4", "Guest A", "VIS-1", "Egypt", "Z2",
                                                "2026-10-05 09:00", "2026-10-05 12:00").id
        second = self.sys.request_visitor_permit("D4", "Guest B", "VIS-2", "Egypt", "Z2",
                                                 "2026-10-06 09:00", "2026-10-06 12:00").id
        self.run_console(f"A1\n3\n{first}\ny\n0\n0\n")
        self.run_console(f"A1\n3\n{second}\nn\nNo reason given by host\n0\n0\n")
        statuses = {v.id: v.status for v in self.data.visitor_requests}
        self.assertEqual(statuses[first], RequestStatus.APPROVED)
        self.assertEqual(statuses[second], RequestStatus.REJECTED)

    def test_admin_marks_fine_paid_through_menu(self):
        self.car("D1", "ABC")
        self.sys.record_violation("S1", "ABC", "Egypt", "R05", "Z1", self.sys.now(), "IMG-1")
        fine_id = self.data.fines[0].id
        self.run_console(f"A1\n4\n{fine_id}\nBANK-1\n0\n0\n")
        self.assertEqual(self.data.fines[0].status, FineStatus.PAID)

    # ---------------- security / facilities / IT ----------------
    def test_security_records_violation_and_checks_gate(self):
        self.car("D1", "ABC")
        out = self.run_console("S1\n1\nABC\nEgypt\nR05\nZ1\n2026-10-01 09:30\nIMG-7\n0\n0\n")
        self.assertEqual(len(self.data.violations), 1)
        self.assertIn("R05", out)
        out = self.run_console("S1\n2\nZ9\n0\n0\n")
        self.assertIn("No gate for that zone", out)
        self.assertIn("Unknown gate", self.run_console("S1\n4\nZ9\n0\n0\n"))

    def test_facilities_schedules_closure_through_menu(self):
        self.run_console("F1\n1\nZ3\nResurfacing\n2026-10-05 08:00\n2026-10-05 12:00\n0\n0\n")
        self.assertEqual(self.data.closures[0].reason, "Resurfacing")

    def test_it_sends_occupancy_marks_outage_and_reads_logs(self):
        self.run_console("I1\n2\nZ1\n60\n0\n0\n")
        self.assertEqual(self.sys.get_zone_info("Z1").available, 40)
        self.run_console("I1\n3\nZ1\n0\n0\n")
        self.assertEqual(self.sys.get_zone_info("Z1").status, "Unavailable")
        out = self.run_console("I1\n1\n0\n0\n")
        self.assertIn("Error records", out)

    def test_unknown_user_and_invalid_menu_choice(self):
        out = self.run_console("X9\nD1\n42\n0\n0\n")
        self.assertIn("No account with this ID", out)
        self.assertIn("Not an option", out)
