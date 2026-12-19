"""Screens used by drivers (students and staff): vehicles, permit requests, permits and fines.

The class is a mixin: it expects `self._view`, `self._system` (and `self._gates`
for staff screens) to be provided by AppController. Screens only read input,
call one ParkingSystem method and print the result.
"""
from parking.models.enums import RequestStatus
from parking.models.user import Driver


class DriverScreens:
    """Screens used by drivers (students and staff): vehicles, permit requests, permits and fines."""

    def _register_vehicle(self, user: Driver) -> None:
        """Console screen: register vehicle."""
        v = self._view
        v.title("Register a vehicle")
        plate = v.ask_text("Plate number")
        region = v.ask_text("Issuing country / region")
        vehicle_type = v.ask_text("Vehicle type (car, motorbike...)")
        v.result(self._system.register_vehicle(user.id, plate, region, vehicle_type))

    def _show_my_vehicles(self, user: Driver) -> None:
        """Console screen: show my vehicles."""
        self._view.title("My vehicles")
        vehicles = self._system.get_vehicles_of(user.id)
        if not vehicles:
            self._view.line("  No vehicles registered.")
        for vehicle in vehicles:
            self._view.line(f"  #{vehicle.id} | {vehicle.plate} ({vehicle.region}) | {vehicle.type}")

    def _apply_for_permit(self, user: Driver) -> None:
        """Console screen: apply for permit."""
        v = self._view
        v.title("Apply for a permit")
        vehicles = self._system.get_vehicles_of(user.id)
        if not vehicles:
            v.line("  Register a vehicle first.")
            return
        v.line("Your vehicles:")
        for car in vehicles:
            v.line(f"  #{car.id}  {car.plate} ({car.region})")
        v.line(f"Zones allowed for {user.category.value}:")
        for z in self._system.data.zones:
            if z.allows_category(user.category):
                v.line(f"  {z.id}  {z.name}")
        v.line("Terms:")
        for t in self._system.data.terms:
            v.line(f"  {t.id}  {t.name}")

        vehicle_id = v.ask_number("Vehicle #")
        zone_id = v.ask_text("Zone ID")
        term_id = v.ask_text("Term ID")
        v.result(self._system.apply_for_permit(user.id, vehicle_id, zone_id, term_id))

    def _show_my_requests(self, user: Driver) -> None:
        """Console screen: show my requests."""
        v = self._view
        v.title("My permit requests")
        requests = self._system.get_requests_of(user.id)
        if not requests:
            v.line("  No requests yet.")
        for r in requests:
            extra = ""
            if r.status == RequestStatus.WAITLISTED:
                # only the position number, never other people's names or plates
                extra = f"  position {self._system.get_waiting_position(r.id, user.id)}"
            elif r.status == RequestStatus.REJECTED:
                extra = f"  reason: {r.rejection_reason}"
            elif r.status == RequestStatus.APPROVED:
                extra = f"  permit #{r.permit_id}"
            v.line(f"  Request #{r.id}  zone {r.zone_id}  {r.status.value}{extra}")

    def _show_my_permits(self, user: Driver) -> None:
        """Console screen: show my permits."""
        v = self._view
        v.title("My permits")
        permits = self._system.get_permits_of(user.id)
        if not permits:
            v.line("  No permits yet.")
            return
        for p in permits:
            v.line(f"  {p.describe()}  [{p.get_state(self._system.now()).value}]")
        if not v.ask_yes_no("Do you want to cancel one of them?"):
            return
        permit_id = v.ask_number("Permit #")
        sure = v.ask_yes_no("Are you sure? This can't be undone")
        v.result(self._system.cancel_permit(user.id, permit_id, sure))

    def _show_my_fines(self, user: Driver) -> None:
        """Console screen: show my fines."""
        v = self._view
        v.title("My fines")
        fines = self._system.view_fines(user.id)
        if not fines:
            v.line("  No fines. Good driving!")
        for f in fines:
            v.line(f"  Fine #{f.id}  {f.amount:g} EGP  {f.status.value}")
