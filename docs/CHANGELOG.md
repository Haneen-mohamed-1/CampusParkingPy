# Changelog

## Phase 3 – review fixes

- `check_eligibility` now returns a `Result` instead of a string that was parsed with `startswith`.
- `PermitRequest.set_status`, `approve` and `reject` check the Phase 2 state diagram and raise `ValueError` for invalid transitions.
- `is_blank` is a public helper (was the private `_blank` imported across modules); imports in `parking_system.py` are ordered.
- Renamed methods to the Phase 2 class-diagram names: `apply_for_permit`, `request_visitor_permit`, `view_fines`, `view_error_logs`, `open_barrier`.
- Added the missing diagram methods `ParkingZone.is_open/get_data_status`, `ZoneClosure.validate`, `VisitorRequest.validate`, `ErrorLog.record`, `Term.contains`; the two remaining differences are listed in ARCHITECTURE.md.
- Cancelling an expired permit is refused (Phase 2 sequence 12.3 and state diagram 14.2: only Upcoming or Valid permits can be cancelled), so it no longer promotes a waiting request.
- Vehicle registration names the missing fields (UC-01 flow 4a).
- Added the "Handle Entry Exception" use case: `GateService.handle_entry_exception`, `ParkingSystem.handle_entry_exception`, security menu item; every manual decision is saved in the error records.
- Added `.gitignore` (caches, coverage files, generated data JSON).
- Added `tests/test_validation_gaps.py` (29 tests: UC-05 exception flows, term and rule validation, eligibility, state guards, Phase 2 method names and behaviours); 93 tests, 97 % coverage.

## Phase 3 – quality update

- Added the refined class diagram (`docs/diagrams/`, draw.io source, PNG and SVG) and the Phase 2 name mapping in ARCHITECTURE.md.
- Renamed the permit state enumeration `PermitState` to `PermitStatus` to match the Phase 2 diagrams.
- Split `AppController` (about 400 lines) into the session loop and four role-screen classes in `parking/controllers/screens/`.
- Added docstrings, type hints on the traced public signatures, and cleaned all flake8 warnings.
- Added 12 role-screen console tests (64 tests in total, 95 % statement coverage).
- Added `docs/MANUAL_TEST_TABLE.md` with 14 scenarios, 7 console screenshots and the generator `tests/manual_table_generator.py`.

## Phase 3 – final version

- Split the business rules of ParkingSystem into seven services (vehicle, permit, zone, visitor, gate, fine, identity). ParkingSystem is still the control class from our Phase 2 class diagram.
- Admin-only screens are checked by role, and drivers only see their own queue positions.
- Added closure notices for drivers, gate exit during a closure, occupancy service outage and recovery (IT menu), and a My Vehicles screen.
- Visitor requests are checked again at approval time (zone and new closures).
- Plate and region matching ignores case and spaces. Dates, numbers and yes/no answers are validated, and wrong input asks again.
- Approvals are locked so two approvals at the same moment can't pass the permit limit.
- Data is saved to JSON safely (written to a temporary file first, then replaced).
- 33 new tests were added to the 19 original ones (52 in total).
