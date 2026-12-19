# Campus Parking Management System — Phase 3

**Team T16 · TA Dina Amr**  
A console-based Python MVC prototype implementing our Phase 2 analysis, modeling and verification design (FR1–FR10, UC-01–UC-07, AT-01–AT-18).

## Team

| Student name | ID |
| --- | --- |
| Amr Ahmed Elsayed Farag | 20256083 |
| Haneen Mohamed Mahmoud | 20257022 |
| Hamdi Hamid Alsaidi | 20245109 |
| Ahmed Hamda Farag | 20265113 |
| Khaled Mohamed Khaled | 20255117 |

## Quick start

Python 3.8 or later; no external packages are needed. Extract the ZIP, open a terminal in the `CampusParkingPy` folder (where `main.py` is), and run:

```bash
python main.py
python -m unittest discover -s tests -v
```

If your system uses `python3`, substitute it for `python`. A fresh `data/parking_data.json` is created automatically. On subsequent runs the same file is loaded. Use a different folder to keep the demo separate:

```bash
python main.py demo_data
```

The identity service is simulated by the IDs below; these are **not production credentials**.

| ID | Name | Role |
| --- | --- | --- |
| D1 | Ahmed | Student driver |
| D2 | Sara | Student driver |
| D3 | Omar | Student driver |
| D4 | Dr. Mona | Staff driver |
| A1 | Karim | Parking administrator |
| S1 | Hany | Security officer |
| F1 | Nour | Facilities staff |
| I1 | Youssef | IT staff |

The demo term T1 is 1 September 2026 – 31 January 2027. Z1 has a two-permit limit for students to demonstrate the waiting list. After that term ends, a new term and permit rule can be configured using the administrator menu. The fresh demo includes illustrative university fine rules, including R05 (250 EGP) for AT-17; use the actual university tariff if provided.

## Project structure

```text
main.py                      Composition root and entry point
parking/
  models/                    Phase 2 entity classes and enums
  controllers/
    app_controller.py         Session loop and role menus
    screens/                  One screen class per role (driver, shared, admin, staff)
    parking_system.py         Phase 2 control class / facade
    gate_controller.py        Simulated physical gate adapter
  services/
    base.py                   Common model lookups and clock
    vehicle_service.py        FR1
    permit_service.py         FR2–FR5
    zone_service.py           FR6–FR7
    visitor_service.py        FR8
    gate_service.py           FR9
    fine_service.py           FR10
    identity_service.py       Simulated identity and error records
  views/console_view.py       Input and output only
  storage/                   DataStore, JSON implementation, demo data
  utils/                     Clock, Result, validation, date helpers
tests/
  test_acceptance.py          Original 18 acceptance tests + save/load
  test_edge_cases.py          Boundaries, ownership, concurrent approvals
  test_validation_gaps.py     Visitor, term, rule and state-transition guards
  test_storage_and_console.py  Integration and persistence checks
  test_role_screens.py        Console tests for every role's screens
  manual_table_generator.py   Runs the manual scenarios, writes the table and screenshots
  replay_demo.py              Repeatable console transcript
docs/
  ARCHITECTURE.md             Layers, SOLID mapping, Phase 2 name mapping
  diagrams/                   Refined class diagram (.drawio, .png, .svg)
  screenshots/                Console screenshots of the manual scenarios
  MANUAL_TEST_TABLE.md        14 manual scenarios with expected/actual/Pass
  coverage_report.txt         Statement coverage per file
  REQUIREMENTS_TRACEABILITY.md
  TESTING_REPORT.md
  automated_test_results.txt
  MANUAL_TESTING.md
  manual_test_input.txt
  manual_test_run.txt
  CHANGELOG.md
```

## MVC and refined design

The original `ParkingSystem` control class remains the coordinator described in Phase 2. Its focused services now contain the business rules instead of one large controller. Views handle console input/output only; controllers route actions; models hold state; `DataStore` handles persistence.

```text
User -> ConsoleView <-> AppController
                            |
                       ParkingSystem <----- GateController
                            |
                  focused business services
                            |
       Phase 2 model objects / ParkingData
                            |
                   DataStore / JsonDataStore
```

`AppController` calls `DataStore.save()` after completed actions; the services never perform disk I/O or console I/O. The application uses a single ParkingSystem instance for a console session. A lock makes permit check-and-write operations sequential within that instance. JSON saves are written to a temporary file and replaced atomically to avoid a partially-written previous file.

See [Architecture and design](docs/ARCHITECTURE.md) for how the refined design maps to the Phase 2 class and sequence diagrams.

## Requirements and tests

| FR | Implemented functionality |
| --- | --- |
| FR1 | Register vehicles; unique plate + region; view own vehicles |
| FR2 | Configure terms and category-specific permit limits |
| FR3 | Pending/waitlisted requests, eligibility, idempotent approval and rejection |
| FR4 | FIFO waiting list, owner's position, promotion when capacity is available |
| FR5 | Confirm and cancel own permit only once |
| FR6 | Occupancy, stale data after 30 seconds, unavailable status |
| FR7 | Scheduled closures, driver console notice, alternative zones, exit allowed |
| FR8 | Visitor requests, temporary permits, closure recheck, host access |
| FR9 | Zone/vehicle/time checks, no automatic entry on failed connection |
| FR10 | Violations, fines by rule, payment recorded once |

All original acceptance-test methods were retained. The upgraded test suite contains 93 tests (97 % statement coverage), including new checks for concurrent approval, console retry/EOF, role restrictions, closure exit, storage recovery, complete JSON round-trips and every role's console screens. The 14 manual scenarios with screenshots are in [docs/MANUAL_TEST_TABLE.md](docs/MANUAL_TEST_TABLE.md). See the [requirements traceability matrix](docs/REQUIREMENTS_TRACEABILITY.md) and [testing report](docs/TESTING_REPORT.md).

## Refined design

The refined class diagram (Phase 2 classes plus the services, storage and clock abstractions, and the role screens) is in [docs/diagrams/refined_class_diagram.png](docs/diagrams/refined_class_diagram.png) with its draw.io source. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains each change by SOLID principle.

## Quality checks

```bash
python -m unittest discover -s tests -v          # 93 tests
pip install coverage flake8
coverage run --source=parking -m unittest discover -s tests && coverage report
flake8 --max-line-length=120 .                   # no warnings
python -m tests.manual_table_generator           # regenerates the manual test table and screenshots
```

## Demonstration checklist

1. Sign in as D1 and register a vehicle. Apply for Z1/T1.
2. Do the same with D2, then D3. D3 becomes Waitlisted (position 1).
3. As A1, approve D1 and D2. As D1, cancel the permit. D3 becomes Pending.
4. As I1, update the Z1 occupancy (60). As a driver, see the 40 available spaces.
5. As F1, schedule a closure. A driver in the affected category sees a closure notice; the security gate allows exit but denies entry during the closure.
6. As D4, request a visitor permit; as A1, approve it; return to D4 to view the permit.
7. As S1, simulate entry and a connection failure. As I1, review error logs.
8. As S1, record a violation; as A1, record payment; the owner can view the paid fine.
9. Exit and restart the program to confirm saved data remains.

To replay our manual test scenario with a fixed clock, run (it does not write into the normal data folder):

```bash
python -m tests.replay_demo
```

## OOP and SOLID

- **Encapsulation:** models expose read-only properties; state changes go through methods e.g. `Fine.mark_paid()` and `Permit.cancel()`.
- **Inheritance:** Driver, Administrator, SecurityOfficer, FacilitiesStaff and ITStaff extend abstract User. TemporaryPermit extends Permit.
- **Polymorphism:** user roles, permit descriptions and kinds, DataStore and Clock implementations can differ behind a shared interface.
- **Abstraction:** User, DataStore and Clock define abstract interfaces.
- **SRP:** services focus on separate requirement groups, ConsoleView on I/O, and JsonDataStore on storage.
- **OCP:** new permit types can extend Permit; new storage or clock implementations can be added without rewriting domain rules.
- **LSP:** a TemporaryPermit can be used wherever a Permit is expected (gate checks, cancellation, persistence).
- **ISP:** DataStore has two methods; Clock has one.
- **DIP:** the injected Clock and DataStore abstractions keep domain logic independent of real time and concrete storage.

## Prototype boundaries

- Sign in checks demo user IDs only; it is not real authentication or a web authorization boundary. All hardware, gate operations, identity and payment are simulated.
- Closure notices appear in the driver's console at sign-in/menu refresh; there is no background push service.
- The RLock prevents concurrent approvals through a **single** ParkingSystem instance; JSON storage is not a multi-process database. Do not run multiple writers on the same data folder.
- A reduced permit limit can leave existing Pending requests waiting for review; approvals still enforce the new limit. No requests are silently deleted.
- The code uses JSON and the same core classes/state transitions as our Phase 2 design. The R05 fine amount is a demo value.
- GitHub repository: https://github.com/Haneen-mohamed-1/Campus-Parking-Management-System-Phase-3-Python-MVC-Prototype
