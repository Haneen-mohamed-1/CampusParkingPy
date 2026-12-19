"""Connects the View (menus) with the ParkingSystem (rules).

It reads a choice, calls the system, shows the result, then saves. The screens
themselves live in `parking/controllers/screens/`, one mixin per role, so this
file only contains the session loop and the role menus.
"""
from parking.controllers.gate_controller import GateController
from parking.controllers.screens import AdminScreens, DriverScreens, SharedScreens, StaffScreens
from parking.models.enums import UserCategory
from parking.models.user import User
from parking.utils.result import Result
from parking.views.console_view import InputEnded


class AppController(DriverScreens, SharedScreens, AdminScreens, StaffScreens):
    """Routes each signed-in role to its menu and screens."""

    def __init__(self, system, store, view) -> None:
        self._system = system
        self._store = store
        self._view = view
        # one gate per zone
        self._gates = {z.id: GateController(f"G-{z.id}", z.id, system) for z in system.data.zones}

    # =================================================================
    # Start screen
    # =================================================================
    def _save(self) -> None:
        """Writes all data through the injected store."""
        self._store.save(self._system.data)

    def run(self) -> None:
        """An EOF / interrupted form must not accidentally become a submission."""
        try:
            self._run_session()
        except (InputEnded, KeyboardInterrupt):
            self._save()
            self._view.line("\nInput ended. Unfinished action cancelled; completed data saved.")

    def _run_session(self) -> None:
        """Sign-in loop: shows the role menu of each user until the user types 0."""
        v = self._view
        v.title("Campus Parking Management System")
        v.line("Phase 3 | Console prototype | University identity simulation")
        v.line("Demo accounts: D1-D3 students, D4 staff driver, A1 admin, S1 security,")
        v.line("               F1 facilities, I1 IT staff")

        menus = {
            "Driver": self._driver_menu,
            "Administrator": self._admin_menu,
            "SecurityOfficer": self._security_menu,
            "FacilitiesStaff": self._facilities_menu,
            "ITStaff": self._it_menu,
        }
        while True:
            v.line()
            user_id = v.ask_text("Sign in with your user ID (or 0 to exit)")
            if v.input_ended or user_id == "0":
                break
            user = self._system.sign_in(user_id.strip())
            if user is None:
                v.result(Result.fail("No account with this ID"))
                continue
            v.line(f"Welcome, {user.name} ({user.role}, {user.category.value})")
            menus[user.role](user)  # polymorphism: each role gets its own menu

        self._save()
        v.line("Data saved. Goodbye!")

    def _menu_loop(self, heading, options, user: User) -> None:
        """Shows a menu again and again until the user picks 0."""
        shown_notices = set()
        while not self._view.input_ended:
            if user.can_drive():
                for zone_id, message in self._system.active_closure_notices(user.id):
                    notice = (zone_id, message)
                    if notice not in shown_notices:
                        self._view.line(f"  [CLOSURE NOTICE] {message}")
                        shown_notices.add(notice)
            self._view.menu(heading, [label for label, _ in options])
            choice = self._view.ask_number("Choose")
            if choice == 0:
                return
            if 1 <= choice <= len(options):
                options[choice - 1][1](user)
            else:
                self._view.line("  Not an option.")
            self._save()

    # =================================================================
    # Menus for each role
    # =================================================================
    def _driver_menu(self, user: User) -> None:
        """Shows the driver menu until the user signs out."""
        self._menu_loop("Driver menu", [
            ("Register a vehicle", self._register_vehicle),
            ("Apply for a permit", self._apply_for_permit),
            ("My requests (status / queue position)", self._show_my_requests),
            ("My permits (cancel)", self._show_my_permits),
            ("Parking information", lambda u: self._show_zones(u.category)),
            ("Request a visitor permit (host)", self._host_visitor),
            ("My visitor requests", self._show_my_visitor_requests),
            ("My fines", self._show_my_fines),
            ("My vehicles", self._show_my_vehicles),
        ], user)

    def _admin_menu(self, user: User) -> None:
        """Shows the admin menu until the user signs out."""
        self._menu_loop("Administrator menu", [
            ("Review pending permit requests", self._review_requests),
            ("Permit settings (terms and limits)", self._permit_settings),
            ("Review visitor requests", self._review_visitors),
            ("Fines and payments", self._fines),
            ("Parking information", lambda u: self._show_zones(UserCategory.STAFF)),
            ("Request a visitor permit (host)", self._host_visitor),
            ("My visitor requests", self._show_my_visitor_requests),
        ], user)

    def _security_menu(self, user: User) -> None:
        """Shows the security menu until the user signs out."""
        self._menu_loop("Security menu", [
            ("Record a violation", self._record_violation),
            ("Gate entry check", lambda u: self._gate_check()),
            ("Parking information", lambda u: self._show_zones(UserCategory.STAFF)),
            ("Gate exit (simulate)", self._gate_exit),
            ("Request a visitor permit (host)", self._host_visitor),
            ("My visitor requests", self._show_my_visitor_requests),
            ("Handle entry exception", self._handle_entry_exception),
        ], user)

    def _facilities_menu(self, user: User) -> None:
        """Shows the facilities menu until the user signs out."""
        self._menu_loop("Facilities menu", [
            ("Schedule a zone closure", self._schedule_closure),
            ("Parking information", lambda u: self._show_zones(UserCategory.STAFF)),
            ("Request a visitor permit (host)", self._host_visitor),
            ("My visitor requests", self._show_my_visitor_requests),
        ], user)

    def _it_menu(self, user: User) -> None:
        """Shows the it menu until the user signs out."""
        self._menu_loop("IT staff menu", [
            ("View error records", self._show_error_logs),
            ("Send an occupancy count (simulate occupancy service)", lambda u: self._send_occupancy()),
            ("Simulate unavailable occupancy service", self._occupancy_outage),
            ("Request a visitor permit (host)", self._host_visitor),
            ("My visitor requests", self._show_my_visitor_requests),
        ], user)
