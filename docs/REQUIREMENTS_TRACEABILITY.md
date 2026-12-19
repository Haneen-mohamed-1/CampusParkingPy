# Requirements Traceability Matrix

Source: team T16 Phase 2, Section 9 (use cases), Section 10 (acceptance test plan, pp. 8–9), Section 11 (class diagram), Sections 12–14 (behavior diagrams).

The original AT-01–AT-18 are in `tests/test_acceptance.py`. Additional checks in `tests/test_edge_cases.py`, `tests/test_validation_gaps.py`, `tests/test_storage_and_console.py` and `tests/test_role_screens.py` address cases not fully covered by the original suite. Manual evidence for each FR is in `MANUAL_TEST_TABLE.md` (M-01 to M-14): FR1 → M-01, M-02; FR2 → M-03; FR3 → M-04, M-05; FR4 → M-06, M-07; FR5 → M-07; FR6 → M-08; FR7 → M-09; FR8 → M-10; FR9 → M-11; FR10 → M-12.

| FR | UC / Phase 2 behavior | Main code (service under parking/services) | Acceptance tests | Added evidence |
| --- | --- | --- | --- | --- |
| FR1 | UC-01 Register Vehicle | VehicleService.register_vehicle, get_vehicles_of | AT-01, AT-02 | Case/whitespace duplicate, region distinction, invalid field types, ownership in UI |
| FR2 | Admin permit settings | PermitService.add_term, configure_rule | AT-03 | Invalid calendar date, Boolean limit, unchanged records |
| FR3 | UC-02 Apply; UC-03 Review | PermitService.apply_for_permit, approve_request, reject_request, check_eligibility | AT-04–AT-07 | Role restriction, duplicate concurrent approval, one remaining place, reason validation |
| FR4 | FIFO waiting list | PermitService._process_waiting_list, get_waiting_position; WaitingList | AT-08, AT-09 | Owner-only position in UI, reject promotion, limit increase |
| FR5 | UC-04 Cancel Permit | PermitService.cancel_permit; Permit.cancel | AT-09, AT-10 | Nonowner denial, confirmation, reapply after cancel |
| FR6 | Zone status | ZoneService.update_occupancy, get_zone_info | AT-11 | Exact 30/31-second boundary, invalid counts, outage and recovery |
| FR7 | Zone closure activity diagram | ZoneService.schedule_closure, active_closure_notices, get_alternative_zones; GateController.check_exit | AT-12 | Notice at closure start, no entry while closed, simulated exit, reopening |
| FR8 | UC-05 Visitor Permit | VisitorService.request_visitor_permit, review_visitor_request, retrieve_visitor_permit | AT-13, AT-14 | Closure after submission, host ownership, rejection reason, validity window |
| FR9 | UC-06 Check Entry | GateService.validate_entry; GateController.check_entry | AT-15, AT-16 | Wrong zone, cancelled permit, network recovery, exact state boundaries |
| FR10 | UC-07 Record Violation | FineService.record_violation, record_payment; Fine.mark_paid | AT-17, AT-18 | R05 from Phase 2 example, role checks, data roundtrip |

## Non-functional and implementation evidence

| Concern | Evidence | Limits |
| --- | --- | --- |
| NFR2 role/ownership | Role-specific menus, admin review guards, ownership on cancel, visitor retrieval and queue display; tests of other-role denial | Demo identity, not production authentication; internal trusted methods may take IDs directly |
| NFR5 failed connection logs | Gate and occupancy simulations log service/time/message, only IT menu reads logs | Simulated integrations |
| Data durability | Atomic JSON replacement; failure test confirms previous bytes preserved; full persistence roundtrip | No multi-process transaction isolation |
| User input | Numeric/yes-no retry, EOF abort, field/date validation | Console interface |
| Maintainability | 7 services, model boundaries, injected Clock and DataStore | No new requirements introduced |

Every functional requirement from Phase 1 (FR1–FR10) is covered, and all 18 acceptance tests from Phase 2 (AT-01 to AT-18) are automated.
