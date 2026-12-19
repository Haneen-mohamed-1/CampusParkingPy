"""Integration checks: the actual console and JSON storage, not only services."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from parking.controllers.app_controller import AppController
from parking.controllers.parking_system import ParkingSystem
from parking.models.enums import FineStatus, RequestStatus
from parking.storage.data_store import JsonDataStore, MemoryDataStore
from parking.views.console_view import ConsoleView
from tests.test_acceptance import ParkingTestCase


class TestStorage(ParkingTestCase):
    def test_atomic_save_preserves_existing_file_on_replace_failure(self):
        with TemporaryDirectory() as folder:
            store = JsonDataStore(folder)
            store.save(self.data)
            path = Path(folder, "parking_data.json")
            original = path.read_bytes()
            self.car("D1", "ABC")
            with patch("parking.storage.data_store.os.replace", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    store.save(self.data)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(folder).glob("*.tmp")), [])

    def test_corrupt_json_is_not_silently_replaced(self):
        with TemporaryDirectory() as folder:
            path = Path(folder, "parking_data.json")
            path.write_text("{invalid")
            with self.assertRaises(ValueError):
                JsonDataStore(folder).load()
            self.assertEqual(path.read_text(), "{invalid")

    def test_roundtrip_queue_and_all_domain_records(self):
        self.sys.configure_rule("A1", "Z1", self.data.users[0].category, "T1", 1)
        req = self.apply("D1", self.car("D1", "A"))
        permit = self.sys.approve_request("A1", req).id
        waiting = self.apply("D2", self.car("D2", "B"))
        vr = self.sys.request_visitor_permit("D4", "Host guest", "VIS", "Egypt", "Z2",
                                             "2026-10-05 09:00", "2026-10-05 12:00").id
        self.sys.review_visitor_request("A1", vr, True)
        self.sys.schedule_closure("F1", "Z3", "Works", "2026-10-05 08:00", "2026-10-05 12:00")
        self.sys.update_occupancy("Z1", 60, self.sys.now())
        self.sys.record_violation("S1", "A", "Egypt", "R05", "Z1", self.sys.now(), "IMG")
        self.sys.record_payment("A1", self.data.fines[0].id, "BANK")
        self.sys.log_error("Gate", "Timeout")
        with TemporaryDirectory() as folder:
            store = JsonDataStore(folder)
            store.save(self.data)
            loaded = store.load()
            system = ParkingSystem(loaded, self.clock)
            self.assertEqual(system.get_waiting_position(waiting, "D2"), 1)
            self.assertTrue(system.retrieve_visitor_permit("D4", vr).ok)
            self.assertEqual(system.get_zone_info("Z1").available, 40)
            self.assertEqual(loaded.closures[0].reason, "Works")
            self.assertEqual(loaded.fines[0].status, FineStatus.PAID)
            self.assertEqual(loaded.fines[0].payment_ref, "BANK")
            self.assertEqual(len(system.view_error_logs("I1")), 1)
            self.assertTrue(system.cancel_permit("D1", permit, True).ok)
            self.assertEqual(loaded.requests[1].status, RequestStatus.PENDING)


class TestConsole(ParkingTestCase):
    def run_console(self, inputs, store=None):
        output = StringIO()
        view = ConsoleView(StringIO(inputs), output)
        AppController(self.sys, store or MemoryDataStore(), view).run()
        return output.getvalue()

    def test_invalid_number_and_yes_no_reprompt(self):
        req = self.apply("D1", self.car("D1", "A"))
        output = self.run_console(f"A1\nnot-number\n1\n{req}\nmaybe\ny\n0\n0\n")
        self.assertIn("Please type a whole number", output)
        self.assertIn("Please enter y or n", output)
        self.assertEqual(self.status(req), RequestStatus.APPROVED)

    def test_eof_does_not_turn_review_into_a_rejection(self):
        req = self.apply("D1", self.car("D1", "A"))
        output = self.run_console(f"A1\n1\n{req}\n")
        self.assertIn("Unfinished action cancelled", output)
        self.assertEqual(self.status(req), RequestStatus.PENDING)

    def test_eof_partial_vehicle_form_does_not_save_vehicle(self):
        output = self.run_console("D1\n1\nABC\nEgypt\n")
        self.assertIn("Unfinished action cancelled", output)
        self.assertEqual(self.data.vehicles, [])

    def test_driver_sees_own_vehicles_not_other_owners(self):
        self.car("D1", "OWN-1")
        self.car("D2", "OTHER-2")
        output = self.run_console("D1\n9\n0\n0\n")
        self.assertIn("OWN-1", output)
        self.assertNotIn("OTHER-2", output)
        self.assertNotIn("Administrator menu", output)

    def test_closure_notice_appears_for_driver_and_exit_is_available(self):
        self.sys.schedule_closure("F1", "Z1", "Maintenance", "2026-10-01 09:00", "2026-10-01 11:00")
        output = self.run_console("D1\n0\nS1\n4\nZ1\n0\n0\n")
        self.assertIn("[CLOSURE NOTICE]", output)
        self.assertIn("Exit allowed", output)

    def test_original_manual_script_works_and_persists_expected_records(self):
        self.clock.set("2026-12-19 01:00:00")
        text = Path(__file__).resolve().parents[1].joinpath("docs/manual_test_input.txt").read_text()
        with TemporaryDirectory() as folder:
            store = JsonDataStore(folder)
            output = self.run_console(text, store)
            data = store.load()
            self.assertIn("Data saved. Goodbye!", output)
            self.assertIn("is Waitlisted", output)
            self.assertIn("Entry approved", output)
            self.assertIn("barrier stays closed", output)
            self.assertIn("Fine marked as Paid", output)
            self.assertEqual(len(data.vehicles), 3)
            self.assertEqual(len(data.permits), 3)
            self.assertEqual(len(data.error_logs), 1)
            self.assertEqual(data.fines[0].status, FineStatus.PAID)
