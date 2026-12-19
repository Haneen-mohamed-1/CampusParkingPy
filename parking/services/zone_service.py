"""FR6–FR7: occupancy status and scheduled closures."""
from parking.models.zone import ZoneClosure
from parking.utils import date_time
from parking.utils.result import Result
from parking.services.base import ServiceBase, is_blank


class ZoneStatusInfo:
    """What the driver sees for one zone (FR6)."""

    def __init__(self, status, text, available=0) -> None:
        self.status = status      # "Open", "Out of date", "Unavailable" or "Closed"
        self.text = text          # full line to show the user
        self.available = available


class ZoneService(ServiceBase):
    """FR6–FR7: occupancy status and scheduled closures."""

    def update_occupancy(self, zone_id, count, time):
        zone = self._find_zone(zone_id)
        if zone is None:
            return Result.fail("Unknown zone")
        if date_time.is_valid(time) and date_time.before(self._clock.now(), time):
            return Result.fail("Occupancy update cannot be in the future")
        return zone.update_occupancy(count, time)

    def get_zone_info(self, zone_id):
        zone = self._find_zone(zone_id)
        if zone is None:
            return ZoneStatusInfo("Unknown", "Unknown zone")
        now = self._clock.now()
        closure = self._active_closure(zone_id, now)
        if closure:
            return ZoneStatusInfo("Closed", f"{zone.name}: Closed ({closure.reason}), reopens at {closure.end}")
        data_status = zone.get_data_status(now)
        if data_status == "Unavailable":
            return ZoneStatusInfo("Unavailable", f"{zone.name}: Unavailable")

        available = zone.get_available_spaces()
        line = f"{zone.name}: {available} spaces available (updated {zone.last_updated})"
        if data_status == "Out of date":
            return ZoneStatusInfo("Out of date", line + " - Out of date", available)
        return ZoneStatusInfo("Open", line, available)

    def schedule_closure(self, staff_id, zone_id, reason, start, end):
        if not self._has_role(staff_id, "FacilitiesStaff"):
            return Result.fail("Only facilities staff can schedule closures")
        if self._find_zone(zone_id) is None:
            return Result.fail("Unknown zone")
        if is_blank(reason):
            return Result.fail("A closure needs a reason")
        if not date_time.is_valid(start) or not date_time.is_valid(end):
            return Result.fail("Times must look like YYYY-MM-DD HH:MM")
        if not date_time.before(start, end):
            return Result.fail("The end time must be after the start time")

        closure_id = self._data.new_id("closure")
        closure = ZoneClosure(closure_id, zone_id, reason, start, end)
        if not closure.validate():
            return Result.fail("The closure details are not valid")
        self._data.closures.append(closure)
        return Result.success(f"Closure #{closure_id} scheduled", closure_id)

    def get_alternative_zones(self, category, closed_zone_id):
        now = self._clock.now()
        return [z for z in self._data.zones
                if z.id != closed_zone_id and z.allows_category(category) and not self._active_closure(z.id, now)]

    def mark_occupancy_unavailable(self, staff_id, zone_id):
        """Simulate an occupancy service disconnection, restricted to IT."""
        if not self._has_role(staff_id, "ITStaff"):
            return Result.fail("Only IT staff can simulate an occupancy outage")
        zone = self._find_zone(zone_id)
        if zone is None:
            return Result.fail("Unknown zone")
        zone.restore_occupancy(0, "")
        return Result.success("Occupancy data is unavailable")

    def active_closure_notices(self, driver_id):
        """In-console notifications for closures relevant to the driver's category."""
        driver = self.find_user(driver_id)
        if driver is None or not driver.can_drive():
            return []
        return [(z.id, self.get_zone_info(z.id).text) for z in self._data.zones
                if z.allows_category(driver.category) and self._active_closure(z.id, self._clock.now())]
