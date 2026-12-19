class ErrorLog:
    """NFR5: every connection failure is saved with the service, time and message."""

    def __init__(self, log_id: int, service_name: str, time: str, message: str) -> None:
        self._id = log_id
        self._service_name = service_name
        self._time = time
        self._message = message

    @staticmethod
    def record(log_id: int, service_name: str, time: str, message: str) -> "ErrorLog":
        """Phase 2 ErrorLog.record(service, msg): create the saved record of one failure."""
        return ErrorLog(log_id, service_name, time, message)

    @property
    def id(self) -> int:
        return self._id

    @property
    def service_name(self) -> str:
        return self._service_name

    @property
    def time(self) -> str:
        return self._time

    @property
    def message(self) -> str:
        return self._message
