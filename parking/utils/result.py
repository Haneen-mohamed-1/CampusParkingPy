"""Every action in the system returns a Result.

If ok is False, message holds the reason (Phase 1 rule: "give a reason and
leave the records unchanged").
"""


class Result:
    """Outcome of a business action: ok or fail, a message and an optional id."""
    def __init__(self, ok: bool, message: str, record_id: int = 0) -> None:
        self.ok = ok
        self.message = message
        self.id = record_id  # id of the created / affected record (0 if none)

    @staticmethod
    def success(message: str, record_id: int = 0) -> "Result":
        return Result(True, message, record_id)

    @staticmethod
    def fail(reason: str) -> "Result":
        return Result(False, reason)

    def __repr__(self):
        return f"Result(ok={self.ok}, message={self.message!r}, id={self.id})"
