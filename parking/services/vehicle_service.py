"""FR1: register vehicles and find a driver’s vehicles."""
from parking.models.vehicle import Vehicle
from parking.utils.result import Result
from parking.services.base import ServiceBase, is_blank
from typing import List, Optional, Union


class VehicleService(ServiceBase):
    """FR1: register vehicles and find a driver’s vehicles."""

    def register_vehicle(self, driver_id: str,
                         plate: Optional[Union[int, str]], region: str, vehicle_type: str) -> Result:
        user = self.find_user(driver_id)
        if user is None or not user.can_drive():
            return Result.fail("Only a signed-in driver can register a vehicle")
        missing = [name for name, value in (("plate", plate), ("region", region), ("type", vehicle_type))
                   if is_blank(value)]
        if missing:
            return Result.fail("Missing fields: " + ", ".join(missing))
        if any(v.matches(plate, region) for v in self._data.vehicles):
            return Result.fail("This plate and region are already registered")

        vehicle_id = self._data.new_id("vehicle")
        self._data.vehicles.append(
            Vehicle(
                vehicle_id,
                driver_id,
                plate.strip().upper(),
                region.strip(),
                vehicle_type.strip()))
        return Result.success(f"Vehicle registered with ID {vehicle_id}", vehicle_id)

    def get_vehicles_of(self, driver_id: str) -> List[Vehicle]:
        return [v for v in self._data.vehicles if v.owner_id == driver_id]
