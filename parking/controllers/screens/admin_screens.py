"""Screens for the parking administrator: permit review, settings, visitors and fines.

The class is a mixin: it expects `self._view`, `self._system` (and `self._gates`
for staff screens) to be provided by AppController. Screens only read input,
call one ParkingSystem method and print the result.
"""
from parking.models.user import User
from parking.models.enums import RequestStatus, UserCategory
from parking.utils.result import Result
from parking.models.user import Administrator


class AdminScreens:
    """Screens for the parking administrator: permit review, settings, visitors and fines."""

    def _review_requests(self, user: Administrator) -> None:
        """Console screen: review requests."""
        v = self._view
        v.title("Pending permit requests")
        pending = self._system.get_pending_requests(user.id)
        if not pending:
            v.line("  Nothing to review.")
            return
        for r in pending:
            eligibility = self._system.check_eligibility(r.id)
            v.line(f"  #{r.id}  driver {r.driver_id}  zone {r.zone_id}  -> {eligibility.message}")
        request_id = v.ask_number("Request # to decide (0 to skip)")
        if request_id == 0:
            return
        if v.ask_yes_no("Approve?"):
            v.result(self._system.approve_request(user.id, request_id))
        else:
            reason = v.ask_text("Reason for rejection")
            v.result(self._system.reject_request(user.id, request_id, reason))

    def _permit_settings(self, user: User) -> None:
        """Console screen: permit settings."""
        v = self._view
        v.title("Permit settings")
        for t in self._system.data.terms:
            v.line(f"  Term {t.id} {t.name}  {t.start} to {t.end}")
        for r in self._system.data.rules:
            v.line(f"  Zone {r.zone_id} / {r.category.value} / {r.term_id}  limit {r.limit}"
                   f"  waiting {len(r.waiting_list.ids)}")
        v.line("  1) Add a term   2) Set a permit limit")
        choice = v.ask_number("Choose")
        if choice == 1:
            term_id = v.ask_text("Term ID")
            name = v.ask_text("Name")
            start = v.ask_text("Start (YYYY-MM-DD HH:MM)")
            end = v.ask_text("End   (YYYY-MM-DD HH:MM)")
            v.result(self._system.add_term(user.id, term_id, name, start, end))
        elif choice == 2:
            zone_id = v.ask_text("Zone ID")
            category_text = v.ask_text("Category (Student / Staff)").strip().capitalize()
            term_id = v.ask_text("Term ID")
            limit = v.ask_number("Limit")
            try:
                category = UserCategory(category_text)
            except ValueError:
                v.result(Result.fail("Unknown category"))
                return
            v.result(self._system.configure_rule(user.id, zone_id, category, term_id, limit))

    def _review_visitors(self, user: Administrator) -> None:
        """Console screen: review visitors."""
        v = self._view
        v.title("Visitor requests")
        pending = [vr for vr in self._system.get_visitor_requests(
            admin_id=user.id) if vr.status == RequestStatus.PENDING]
        if not pending:
            v.line("  Nothing to review.")
            return
        for vr in pending:
            v.line(f"  #{vr.id}  {vr.visitor_name}  {vr.plate}  zone {vr.zone_id}  "
                   f"{vr.visit_start} to {vr.visit_end}  host {vr.host_id}")
        request_id = v.ask_number("Request # (0 to skip)")
        if request_id == 0:
            return
        approve = v.ask_yes_no("Approve?")
        reason = "" if approve else v.ask_text("Reason for rejection")
        v.result(self._system.review_visitor_request(user.id, request_id, approve, reason))

    def _fines(self, user: Administrator) -> None:
        """Console screen: fines."""
        v = self._view
        v.title("Fines")
        fines = self._system.get_all_fines(user.id)
        if not fines:
            v.line("  No fines recorded.")
            return
        for f in fines:
            ref = f"  ref {f.payment_ref}" if f.payment_ref else ""
            v.line(f"  Fine #{f.id}  {f.amount:g} EGP  {f.status.value}{ref}")
        fine_id = v.ask_number("Fine # to mark as Paid (0 to skip)")
        if fine_id == 0:
            return
        ref = v.ask_text("External payment reference")
        v.result(self._system.record_payment(user.id, fine_id, ref))
