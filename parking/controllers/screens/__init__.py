"""Role-specific console screens used by AppController (one mixin per role)."""
from parking.controllers.screens.admin_screens import AdminScreens
from parking.controllers.screens.driver_screens import DriverScreens
from parking.controllers.screens.shared_screens import SharedScreens
from parking.controllers.screens.staff_screens import StaffScreens

__all__ = ["AdminScreens", "DriverScreens", "SharedScreens", "StaffScreens"]
