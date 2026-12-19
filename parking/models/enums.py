from enum import Enum


class UserCategory(Enum):
    """Kind of campus user; decides which zones and permit limits apply (Phase 2 enumeration)."""
    STUDENT = "Student"
    STAFF = "Staff"
    VISITOR = "Visitor"


class RequestStatus(Enum):
    """Life cycle of a permit or visitor request: Pending, Waitlisted, Approved, Rejected."""
    PENDING = "Pending"
    WAITLISTED = "Waitlisted"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class FineStatus(Enum):
    """A fine is Unpaid until an administrator records the payment once."""
    UNPAID = "Unpaid"
    PAID = "Paid"


class PermitStatus(Enum):
    """What a permit "looks like" at a given time (see the Permit state diagram)."""
    UPCOMING = "Upcoming"
    VALID = "Valid"
    EXPIRED = "Expired"
    CANCELLED = "Cancelled"
