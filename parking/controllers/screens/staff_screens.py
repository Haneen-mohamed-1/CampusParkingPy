"""Screens for security, facilities and IT staff: violations, gates, closures and error logs.

The class is a mixin: it expects `self._view`, `self._system` (and `self._gates`
for staff screens) to be provided by AppController. Screens only read input,
call one ParkingSystem method and print the result.
"""
from parking.models.user import User
from parking.utils.result import Result
from parking.models.user import FacilitiesStaff, ITStaff, SecurityOfficer


class StaffScreens:
    """Screens for security, facilities and IT staff: violations, gates, closures and error logs."""

    def _record_violation(self, user: SecurityOfficer) -> None:
        """Console screen: record violation."""
        v = self._view
        v.title("Record a violation")
        for code, amount in self._system.data.fine_amounts.items():
            v.line(f"  {code} = {amount:g} EGP")
        plate = v.ask_text("Plate")
        region = v.ask_text("Region")
        rule_code = v.ask_text("Rule code")
        location = v.ask_text("Location")
        time = v.ask_text("Incident time (YYYY-MM-DD HH:MM)")
        evidence = v.ask_text("Evidence reference (photo no.)")
        v.result(self._system.record_violation(user.id, plate, region, rule_code, location, time, evidence))

    def _gate_check(self) -> None:
        """Console screen: gate check."""
        v = self._view
        v.title("Gate entry check")
        zone_id = v.ask_text("Gate of which zone (Z1 / Z2 / Z3)").strip()
        gate = self._gates.get(zone_id)
        if gate is None:
            v.line("  No gate for that zone.")
            return
        permit_id = v.ask_number("Permit #")
        plate = v.ask_text("Plate")
        region = v.ask_text("Region")
        online = not v.ask_yes_no("Simulate a connection failure?")
        gate.set_online(online)
        v.result(gate.check_entry(permit_id, plate, region))
        gate.set_online(True)

    def _handle_entry_exception(self, user: SecurityOfficer) -> None:
        """Console screen: the officer decides by hand when a gate check failed or was denied."""
        v = self._view
        v.title("Handle an entry exception")
        gate_id = v.ask_text("Gate ID (for example G-Z1)")
        allow = v.ask_yes_no("Let the vehicle in?")
        note = v.ask_text("Note")
        v.result(self._system.handle_entry_exception(user.id, gate_id, allow, note))

    def _gate_exit(self, user: SecurityOfficer) -> None:
        """Console screen: gate exit."""
        gate = self._gates.get(self._view.ask_text("Gate of which zone (Z1 / Z2 / Z3)"))
        self._view.result(gate.check_exit() if gate else Result.fail("Unknown gate"))

    def _occupancy_outage(self, user: User) -> None:
        """Console screen: occupancy outage."""
        zone_id = self._view.ask_text("Zone ID")
        self._view.result(self._system.mark_occupancy_unavailable(user.id, zone_id))

    def _schedule_closure(self, user: FacilitiesStaff) -> None:
        """Console screen: schedule closure."""
        v = self._view
        v.title("Schedule a zone closure")
        zone_id = v.ask_text("Zone ID")
        reason = v.ask_text("Reason")
        start = v.ask_text("Start (YYYY-MM-DD HH:MM)")
        end = v.ask_text("End   (YYYY-MM-DD HH:MM)")
        v.result(self._system.schedule_closure(user.id, zone_id, reason, start, end))

    def _show_error_logs(self, user: ITStaff) -> None:
        """Console screen: show error logs."""
        v = self._view
        v.title("Error records")
        logs = self._system.view_error_logs(user.id)
        if not logs:
            v.line("  No errors recorded.")
        for e in logs:
            v.line(f"  {e.time}  {e.service_name}  {e.message}")

    def _send_occupancy(self) -> None:
        """Console screen: send occupancy."""
        v = self._view
        v.title("Occupancy service (simulation)")
        zone_id = v.ask_text("Zone ID")
        count = v.ask_number("Occupied spaces")
        v.result(self._system.update_occupancy(zone_id, count, self._system.now()))
