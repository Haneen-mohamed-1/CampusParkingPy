# Architecture and Phase 2 design mapping

## Refined architecture

```mermaid
flowchart TD
    Human["Driver / Admin / Security / Facilities / IT"] --> View["ConsoleView"]
    View <--> Controller["AppController"]
    Controller --> Facade["ParkingSystem — Phase 2 control class"]
    Controller --> Gate["GateController — simulated gate"]
    Gate --> Facade
    Facade --> Services["Vehicle · Permit · Zone · Visitor · Gate · Fine · Identity services"]
    Services --> Model["ParkingData and Phase 2 models"]
    Services --> Clock["Clock interface"]
    Controller --> Store["DataStore interface"]
    Store --> JSON["JsonDataStore"]
    Store --> Model
```

All services share one model and clock. ParkingSystem serializes public service actions with an RLock. The controller saves the resulting data via an injected store. Services never call input(), print() or file operations.

## Existing design relationships (Phase 2 §11)

| Design concept | Original class retained | Implementation |
| --- | --- | --- |
| Abstract User | User | Driver, Administrator, SecurityOfficer, FacilitiesStaff, ITStaff inherit it |
| Permit generalization | Permit, TemporaryPermit | TemporaryPermit inherits Permit |
| Rule owns waiting list | PermitRule, WaitingList | Each rule constructs its own WaitingList |
| Closure belongs to zone | ParkingZone, ZoneClosure | Closure has a zone ID; stored collections preserve the relationship |
| Violation owns fine | Violation, Fine | Violation creates a fine; fine stores its violation ID |
| Sequence coordinator | ParkingSystem | Public methods delegate to services |
| Physical gate integration | GateController | Entry delegates to ParkingSystem; exit is simulated independently |

## Sequence example: approve and issue exactly once

1. AppController forwards the admin ID and request ID to ParkingSystem.approve_request.
2. ParkingSystem acquires its single-instance lock and invokes PermitService.
3. Service verifies role, request state, eligibility and current approved count.
4. If eligible and space remains, create a Permit and update the PermitRequest to Approved.
5. A repeated approval returns the existing permit ID without creating another permit.
6. Controller displays the Result and saves through JsonDataStore.

## State transitions (Phase 2 §14)

| Object | Transition / behavior | Code |
| --- | --- | --- |
| PermitRequest | Pending or Waitlisted on apply; Waitlisted → Pending FIFO promotion; Pending → Approved/Rejected | PermitService.apply_for_permit, _process_waiting_list, approve_request, reject_request |
| Permit | Upcoming → Valid → Expired by time (exclusive end); Cancelled if owner cancels | Permit.get_state, Permit.cancel, PermitService.cancel_permit |
| ParkingZone | Open/current, stale after 30 seconds, unavailable, closed during active closure | ZoneService.get_zone_info, update_occupancy, mark_occupancy_unavailable |
| VisitorRequest | Pending → Approved or Rejected | VisitorService.review_visitor_request |

## Refined class diagram (Phase 3)

![Refined class diagram](diagrams/refined_class_diagram.png)

Editable source: [Refined_Class_Diagram.drawio](diagrams/Refined_Class_Diagram.drawio) (open it at app.diagrams.net). Vector version: [refined_class_diagram.svg](diagrams/refined_class_diagram.svg).

The diagram shows what changed from the Phase 2 class diagram. The Phase 2 domain classes are unchanged (bottom box). The refinement adds the layers around them:

| Refinement | Why (SOLID) |
| --- | --- |
| `ParkingSystem` stays the Phase 2 control class but only delegates to seven services (`VehicleService`, `PermitService`, `ZoneService`, `VisitorService`, `GateService`, `FineService`, `IdentityService`) | **S**: one service per requirement group instead of one large controller |
| Every service extends `ServiceBase` and receives `ParkingData` and a `Clock` | **L**: services are used the same way; **D**: they depend on the `Clock` abstraction |
| `DataStore` interface with `JsonDataStore` and `MemoryDataStore`; `Clock` interface with `SystemClock` and `FixedClock` | **O/D**: new storage or time sources can be added without changing business rules; tests use the in-memory/fixed versions |
| `AppController` is split into role screens (`DriverScreens`, `SharedScreens`, `AdminScreens`, `StaffScreens`) in `parking/controllers/screens/` | **S/I**: each role's screens live in their own small class; the controller keeps only the session loop and menus |
| `ConsoleView` only reads and prints | **S**: no business rules in the view (MVC) |

## Names that match the Phase 2 diagrams

| Phase 2 name | Code name | File |
| --- | --- | --- |
| `PermitStatus` (Upcoming, Valid, Expired, Cancelled) | `PermitStatus` | `parking/models/enums.py` |
| `RequestStatus` | `RequestStatus` | `parking/models/enums.py` |
| `UserCategory` | `UserCategory` | `parking/models/enums.py` |
| `viewErrorLogs()` | `ParkingSystem.view_error_logs()` | `parking/controllers/parking_system.py` |
| Methods such as `checkEligibility`, `isValidFor`, `hasRoom`, `getPosition`, `markPaid` | the same names in snake_case (`check_eligibility`, `is_valid_for`, ...) | models and services |
| `applyForPermit`, `requestVisitorPermit`, `viewFines`, `viewErrorLogs` | `apply_for_permit`, `request_visitor_permit`, `view_fines`, `view_error_logs` | `PermitService`, `VisitorService`, `FineService`, `IdentityService` (also on `ParkingSystem`) |
| `signIn` | `sign_in` | `IdentityService` / `ParkingSystem` (the simulated identity service, not on `User`) |
| `openBarrier` | `open_barrier` | `GateController` |
| `isOpen`, `getDataStatus` | `is_open`, `get_data_status` | `ParkingZone`; `ZoneService.get_zone_info` uses `get_data_status` |
| `validate` | `validate` | `ZoneClosure`, `VisitorRequest`; used by `ZoneService.schedule_closure` and `VisitorService.request_visitor_permit` |
| `ErrorLog.record`, `Term.contains` | `ErrorLog.record`, `Term.contains` | `error_log.py`, `permit_rule.py` |
| `releaseAllocation` | not implemented | The approved count is computed from the requests and permits (`PermitService._count_approved`), so there is no stored counter to release. Cancelling a permit frees the place automatically. |
| `handleEntryException` | `handle_entry_exception` | `GateService`, `ParkingSystem`, security menu "Handle entry exception"; a failed gate check still saves an `ErrorLog` and keeps the barrier closed (UC-06 alt. flow 2a), and the officer's manual decision is saved as an error record too. |

This refinement preserves the model relationships and workflow names of Phase 2.
