# Phase 3 validation report

## Actual test results

Validated on Python 3.12, 19 December 2026.

| Test suite | Executed | Passed | Failed |
| --- | ---: | ---: | ---: |
| Original acceptance suite (AT-01–AT-18 + JSON roundtrip) | 19 | 19 | 0 |
| Added edge-case suite | 24 | 24 | 0 |
| Added storage and console integration suite | 9 | 9 | 0 |
| Added role-screen console suite (driver, admin, security, facilities, IT) | 12 | 12 | 0 |
| Added validation-gap suite (visitor, term, rule, state-transition guards, Phase 2 method names and Phase 2 behaviours) | 29 | 29 | 0 |
| **Total** | **93** | **93** | **0** |

Command executed from the project root:

```bash
python -m unittest discover -s tests -v
```

The unedited command output is in `automated_test_results.txt`. The original 19 tests also passed before refactoring, and the original test file is unchanged.

## Coverage and code quality

| Check | Command | Result |
| --- | --- | --- |
| Statement coverage of `parking/` | `coverage run --source=parking -m unittest discover -s tests` then `coverage report` | **97 %** (1760 statements, 61 not executed) |
| Style (PEP 8, line length 120) | `flake8 --max-line-length=120 .` | 0 warnings |
| Docstrings | every class and every public method of `ParkingSystem`, the controllers and the screens | present |
| Type hints | return type on about half of the functions (all public service signatures traced from the tests); remaining ones are simple getters | partial |

The per-file coverage report is in `coverage_report.txt`. Install the tools with `pip install coverage flake8`.

## Manual evidence

`docs/MANUAL_TEST_TABLE.md` has 14 scenarios (M-01 to M-14) mapped to the acceptance tests. Each row lists steps, expected result, the actual console output and Pass/Fail. Seven console screenshots are in `docs/screenshots/`. Regenerate everything with `python -m tests.manual_table_generator` (14/14 pass).

## Notable new scenarios

- Two admin threads approve the same request; one permit is created and returned to both.
- Two admins with only one remaining place; one approval succeeds, the other remains pending.
- Queue promotion on rejection and increased limits, privacy of another driver's waiting position.
- Nonowner cancellation, cancelled permits, incorrect vehicle and zone, exact validity boundaries.
- 30/31-second data freshness, invalid occupancy counts, unavailable occupancy recovery.
- Closure notices and safe simulated exit during a closure; visitor approval rechecks added closures.
- R05 fine reads its amount from configured sample data; only administrators record payments.
- Invalid console numbers/yes-no answers retry; unfinished forms do not submit on EOF.
- Simulated atomic replace failure leaves previous JSON bytes intact.
- Full persistence roundtrip of permits, waiting list, temporary permits, fines, closures, occupancy and error records.

## Integration demonstration
Our manual scenario was replayed with the actual app controller, fresh sample records and a fixed clock. It covered registration, duplicate rejection, waiting list, approvals, cancellation/promotion, occupancy, closure, successful gate entry, connection failure and IT logs, fine payment, visitor permit and restart. The console transcript is included in `manual_test_run.txt`.

Run again with:

```bash
python -m tests.replay_demo
```

A passing suite is evidence for these tested scenarios, not a proof of full correctness or real hardware readiness. Authentication, payment, sensors and hardware are simulated, and multi-process concurrent JSON writing is out of scope.
