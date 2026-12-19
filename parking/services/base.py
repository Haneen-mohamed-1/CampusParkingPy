"""Shared access to the model and the injected clock.

Services use the same data; only ParkingSystem coordinates public actions.
"""


def is_blank(text):
    return not isinstance(text, str) or not text.strip()


class ServiceBase:
    """Common model lookups; no console or storage dependency."""

    def __init__(self, data, clock) -> None:
        self._data = data
        self._clock = clock

    def find_user(self, user_id):
        return next((u for u in self._data.users if u.id == user_id), None)

    def _has_role(self, user_id, role):
        user = self.find_user(user_id)
        return user is not None and user.role == role

    def _find_vehicle(self, vehicle_id):
        return next((v for v in self._data.vehicles if v.id == vehicle_id), None)

    def _find_zone(self, zone_id):
        return next((z for z in self._data.zones if z.id == zone_id), None)

    def _find_term(self, term_id):
        return next((t for t in self._data.terms if t.id == term_id), None)

    def _find_request(self, request_id):
        return next((r for r in self._data.requests if r.id == request_id), None)

    def _find_rule(self, zone_id, category, term_id):
        return next((r for r in self._data.rules if r.same_as(zone_id, category, term_id)), None)

    def _rule_for_request(self, request):
        driver = self.find_user(request.driver_id)
        if driver is None:
            return None
        return self._find_rule(request.zone_id, driver.category, request.term_id)

    def find_permit(self, permit_id):
        return next((p for p in self._data.permits if p.id == permit_id), None)

    def _active_closure(self, zone_id, at):
        return next((c for c in self._data.closures if c.zone_id == zone_id and c.is_active(at)), None)
