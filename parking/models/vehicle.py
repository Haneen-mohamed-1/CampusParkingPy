from parking.utils.validation import vehicle_key


class Vehicle:
    """A registered vehicle; plate and region together are unique (FR1)."""
    def __init__(self, vehicle_id: int, owner_id: str, plate: str, region: str, vehicle_type: str) -> None:
        self._id = vehicle_id
        self._owner_id = owner_id
        self._plate = plate
        self._region = region
        self._type = vehicle_type

    @property
    def id(self) -> int:
        return self._id

    @property
    def owner_id(self) -> str:
        return self._owner_id

    @property
    def plate(self) -> str:
        return self._plate

    @property
    def region(self) -> str:
        return self._region

    @property
    def type(self) -> str:
        return self._type

    def matches(self, plate: str, region: str) -> bool:
        """FR1: a vehicle is identified by its plate + issuing region together."""
        return vehicle_key(self._plate, self._region) == vehicle_key(plate, region)
