from parking.utils.result import Result


class GateController:
    """A gate at the entrance of one zone (FR9).

    It sends each check to the ParkingSystem. If the connection is down,
    it NEVER opens by itself: it saves an error record and calls security.
    """

    def __init__(self, gate_id, zone_id, system) -> None:
        self._gate_id = gate_id
        self._zone_id = zone_id
        self._system = system
        self._online = True
        self._times_opened = 0
        self._times_exited = 0

    @property
    def gate_id(self):
        return self._gate_id

    @property
    def zone_id(self):
        return self._zone_id

    @property
    def times_opened(self):
        return self._times_opened

    def set_online(self, online) -> None:
        """Used to simulate a connection failure in the demo and in the tests."""
        self._online = online

    def check_entry(self, permit_id, plate, region):
        if not self._online:
            self._system.log_error(f"ParkingSystem (from gate {self._gate_id})", "Entry check timed out, no answer")
            return Result.fail("Check failed: barrier stays closed, security officer notified")
        result = self._system.validate_entry(permit_id, plate, region, self._zone_id)
        if result.ok:
            self.open_barrier()
        return result

    def check_exit(self):
        """FR7: a scheduled closure never traps a car already inside.

        Simulated exit is a separate action; no entry permission is granted.
        """
        self._times_exited += 1
        return Result.success("Exit allowed (including during a zone closure)")

    def open_barrier(self) -> None:
        self._times_opened += 1  # real hardware is out of scope
