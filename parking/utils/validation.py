"""Normalization for vehicle identifiers shared by registrations and gates."""
from typing import Tuple


def vehicle_key(plate: str, region: str) -> Tuple[str, str]:
    """Ignore case and surrounding whitespace, without altering punctuation."""
    if not isinstance(plate, str) or not isinstance(region, str):
        return None
    return plate.strip().upper(), region.strip().casefold()
