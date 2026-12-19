"""Identity simulation and NFR5 error logs."""
from parking.models.error_log import ErrorLog
from parking.services.base import ServiceBase
from parking.models.user import Administrator, Driver, FacilitiesStaff, ITStaff, SecurityOfficer
from typing import Any, List, Union


class IdentityService(ServiceBase):
    """Identity simulation and NFR5 error logs."""

    def sign_in(self, user_id: str) -> Union[FacilitiesStaff, Administrator, ITStaff, SecurityOfficer, Driver]:
        """The identity service is simulated by the user list."""
        return self.find_user(user_id)

    def log_error(self, service: str, message: str) -> None:
        self._data.error_logs.append(ErrorLog.record(self._data.new_id("error"), service, self._clock.now(), message))

    def view_error_logs(self, user_id: str) -> List[Union[Any, ErrorLog]]:
        if not self._has_role(user_id, "ITStaff"):  # only authorized IT staff
            return []
        return list(self._data.error_logs)
