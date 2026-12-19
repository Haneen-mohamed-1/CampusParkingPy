"""Screens that every role can open: parking information and visitor permits.

The class is a mixin: it expects `self._view`, `self._system` (and `self._gates`
for staff screens) to be provided by AppController. Screens only read input,
call one ParkingSystem method and print the result.
"""
from parking.models.enums import UserCategory
from parking.models.user import Driver


class SharedScreens:
    """Screens that every role can open: parking information and visitor permits."""

    def _show_zones(self, category: UserCategory) -> None:
        """Console screen: show zones."""
        v = self._view
        v.title(f"Parking information  (now: {self._system.now()})")
        for z in self._system.data.zones:
            info = self._system.get_zone_info(z.id)
            v.line(f"  {z.id}  {info.text}")
            if info.status == "Closed":
                v.line("      Other open zones for you:")
                for alt in self._system.get_alternative_zones(category, z.id):
                    v.line(f"        - {alt.id} {alt.name}")
                v.line("      (you still need a valid permit for the zone you enter)")

    def _host_visitor(self, user: Driver) -> None:
        """Console screen: host visitor."""
        v = self._view
        v.title("Request a visitor permit")
        name = v.ask_text("Visitor name")
        plate = v.ask_text("Visitor plate")
        region = v.ask_text("Plate country / region")
        zone_id = v.ask_text("Zone ID")
        start = v.ask_text("Visit start (YYYY-MM-DD HH:MM)")
        end = v.ask_text("Visit end   (YYYY-MM-DD HH:MM)")
        v.result(self._system.request_visitor_permit(user.id, name, plate, region, zone_id, start, end))

    def _show_my_visitor_requests(self, user: Driver) -> None:
        """Console screen: show my visitor requests."""
        v = self._view
        v.title("My visitor requests")
        requests = self._system.get_visitor_requests(user.id)
        if not requests:
            v.line("  None.")
            return
        for vr in requests:
            v.line(f"  #{vr.id}  {vr.visitor_name}  zone {vr.zone_id}  {vr.status.value}")
        request_id = v.ask_number("Request # to get the permit details (0 to skip)")
        if request_id != 0:
            v.result(self._system.retrieve_visitor_permit(user.id, request_id))
