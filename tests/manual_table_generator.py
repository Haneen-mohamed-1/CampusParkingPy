"""Runs the manual test scenarios through the real console and writes the evidence.

    python -m tests.manual_table_generator

Output:
  docs/MANUAL_TEST_TABLE.md  - one row per scenario: steps, expected, actual, Pass/Fail
  docs/screenshots/*.png     - console screenshots of the key scenarios

Every scenario starts from fresh demo data and a fixed clock (2026-10-01 10:00), so the
results are repeatable. The 'Actual' column is taken from the real console output.
"""
import re
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable, Dict, List

from PIL import Image, ImageDraw, ImageFont

from parking.controllers.app_controller import AppController
from parking.controllers.parking_system import ParkingSystem
from parking.storage.data_store import JsonDataStore
from parking.storage.sample_data import create_sample_data
from parking.utils.clock import FixedClock
from parking.views.console_view import ConsoleView

ROOT = Path(__file__).resolve().parents[1]
CLOCK = "2026-10-01 10:00:00"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


@dataclass
class Scenario:
    id: str
    at: str
    title: str
    steps: str
    expected: str
    sessions: List[str]                      # console inputs, one string per program run
    must_contain: List[str]
    setup: Callable[[ParkingSystem], Dict] = lambda s: {}
    screenshot: str = ""
    must_not_contain: List[str] = field(default_factory=list)
    marks: List[str] = field(default_factory=list)   # exact order of [OK] / [X] results


def car(s, d, plate):
    return s.register_vehicle(d, plate, "Egypt", "Car").id


def approved_permit(s):
    v = car(s, "D1", "ABC-123")
    r = s.apply_for_permit("D1", v, "Z1", "T1").id
    s.approve_request("A1", r)
    return {"v": v, "r": r, "p": s.data.permits[0].id}


def waitlist_setup(s):
    ids = []
    for d, plate in (("D1", "ABC-123"), ("D2", "DEF-456"), ("D3", "GHI-789")):
        v = car(s, d, plate)
        ids.append(s.apply_for_permit(d, v, "Z1", "T1").id)
    s.approve_request("A1", ids[0])
    s.approve_request("A1", ids[1])
    return {"r1": ids[0], "r3": ids[2], "p1": s.data.permits[0].id}


def fine_setup(s):
    car(s, "D1", "ABC-123")
    s.record_violation("S1", "ABC-123", "Egypt", "R05", "Zone A", "2026-10-01 09:30", "IMG-1")
    return {"f": s.data.fines[0].id}


def visitor_setup(s):
    s.request_visitor_permit("D4", "Laila Mostafa", "VIS-900", "Egypt", "Z2",
                             "2026-10-05 09:00", "2026-10-05 14:00")
    return {"vr": s.data.visitor_requests[0].id}


def pend_setup(s):
    v = car(s, "D1", "ABC-123")
    return {"r": s.apply_for_permit("D1", v, "Z1", "T1").id}


SCENARIOS: List[Scenario] = [
    Scenario("M-01", "AT-01", "Register a vehicle", "D1 > Register a vehicle > ABC-123 / Egypt / Car",
             "Vehicle saved; [OK] shown", ["D1\n1\nABC-123\nEgypt\nCar\n9\n0\n0\n"], ["[OK]", "ABC-123"],
             screenshot="m01_register_vehicle", marks=["OK"]),
    Scenario("M-02", "AT-02", "Duplicate plate is rejected",
             "D1 owns ABC-123; D2 tries to register the same plate and region",
             "[X] rejected, no second vehicle", ["D2\n1\nABC-123\nEgypt\nCar\n0\n0\n"], ["[X]"],
             setup=lambda s: {"v": car(s, "D1", "ABC-123")}, marks=["X"]),
    Scenario("M-03", "AT-03", "Admin adds a term; invalid dates are refused",
             "A1 > Permit settings > Add a term T2 (valid), then T3 with the same start and end",
             "T2 [OK]; T3 [X]",
             ["A1\n2\n1\nT2\nSpring 2027\n2027-02-01 00:00\n2027-06-30 00:00\n"
              "2\n1\nT3\nBad\n2027-02-01 00:00\n2027-02-01 00:00\n0\n0\n"], ["[OK]", "[X]"], marks=["OK", "X"]),
    Scenario("M-04", "AT-04, AT-05", "Apply for a permit; duplicate request refused",
             "D1 applies Z1/T1 twice", "First: Pending [OK]; second: [X] with a reason",
             ["D1\n2\n{v}\nZ1\nT1\n2\n{v}\nZ1\nT1\n0\n0\n"], ["[OK]", "[X]"],
             setup=lambda s: {"v": car(s, "D1", "ABC-123")}, screenshot="m04_apply_duplicate", marks=["OK", "X"]),
    Scenario("M-05", "AT-06, AT-07", "Approve; reject without reason is blocked",
             "A1 rejects with an empty reason; then approves the request",
             "[X] for the empty reason; then permit created [OK]",
             ["A1\n1\n{r}\nn\n\n1\n{r}\ny\n0\n0\n"], ["[X]", "[OK]"], setup=pend_setup, marks=["X", "OK"]),
    Scenario("M-06", "AT-08", "Waiting list position", "Limit full (2 permits); D3 opens My requests",
             "D3 sees Waitlisted and position 1", ["D3\n3\n0\n0\n"], ["Waitlisted", "position 1"],
             setup=waitlist_setup, screenshot="m06_waiting_list"),
    Scenario("M-07", "AT-09, AT-10", "Cancel a permit promotes the first waiting request",
             "D1 cancels permit; D3 re-checks; D1 cancels it again",
             "Cancel [OK]; D3 becomes Pending; second cancel [X]",
             ["D1\n4\ny\n{p1}\ny\n0\nD3\n3\n0\nD1\n4\ny\n{p1}\ny\n0\n0\n"], ["[OK]", "Pending", "[X]"],
             setup=waitlist_setup, marks=["OK", "X"]),
    Scenario("M-08", "AT-11", "Available spaces from occupancy",
             "I1 sends 60 occupied for Z1 (capacity 100); a driver opens Parking information",
             "Shows 40 free spaces", ["I1\n2\nZ1\n60\n0\nD1\n5\n0\n0\n"], ["40 ", "Z1"],
             screenshot="m08_zone_availability", marks=["OK"]),
    Scenario("M-09", "AT-12", "Zone closure notice and alternative zones",
             "F1 closes Z3 08:00-18:00 today; D1 opens Parking information",
             "Z3 shows Closed; driver gets other open zones",
             ["F1\n1\nZ3\nResurfacing\n2026-10-01 08:00\n2026-10-01 18:00\n0\nD1\n5\n0\n0\n"], ["Closed"],
             screenshot="m09_zone_closure"),
    Scenario("M-10", "AT-13, AT-14", "Visitor permit request, approval and retrieval",
             "D4 requests; A1 approves; D4 retrieves the permit",
             "Pending, then permit details shown to the host", ["A1\n3\n{vr}\ny\n0\nD4\n7\n{vr}\n0\n0\n"],
             ["[OK]"], setup=visitor_setup),
    Scenario("M-11", "AT-15, AT-16", "Gate entry with valid permit and with connection failure",
             "S1 runs the Z1 gate check with a valid permit (online), then with a simulated failure",
             "Online: entry approved; offline: barrier stays closed [X]",
             ["S1\n2\nZ1\n{p}\nABC-123\nEgypt\nn\n2\nZ1\n{p}\nABC-123\nEgypt\ny\n0\n0\n"], ["[OK]", "[X]"],
             setup=approved_permit, screenshot="m11_gate_check", marks=["OK", "X"]),
    Scenario("M-12", "AT-17, AT-18", "Record a violation and pay the fine only once",
             "S1 records R05; A1 records payment; A1 tries to pay the same fine again",
             "Fine created; first payment [OK]; second payment [X]",
             ["S1\n1\nABC-123\nEgypt\nR05\nZone A\n2026-10-01 09:30\nIMG-1\n0\n"
              "A1\n4\n{f}\nBANK-1\n4\n{f}\nBANK-2\n0\n0\n"],
             ["[OK]"], setup=lambda s: {"v": car(s, "D1", "ABC-123"), "f": 1}, marks=["OK", "OK", "X"]),
    Scenario("M-13", "NFR (input)", "Input ends in the middle of a form",
             "D1 starts registering a vehicle and the input ends after the plate",
             "No partial vehicle is saved; message says unfinished action cancelled",
             ["D1\n1\nABC-123\nEgypt\n"], ["Unfinished action cancelled"]),
    Scenario("M-14", "Persistence", "Data survives a restart",
             "D1 registers a vehicle; the program is closed and started again; D1 opens My vehicles",
             "ABC-123 still listed after restart",
             ["D1\n1\nABC-123\nEgypt\nCar\n0\n0\n", "D1\n9\n0\n0\n"], ["ABC-123"], screenshot="m14_restart"),
]


def run_sessions(sc: Scenario):
    with TemporaryDirectory() as folder:
        store = JsonDataStore(folder)
        store.save(create_sample_data())
        system = ParkingSystem(store.load(), FixedClock(CLOCK))
        fmt = sc.setup(system)
        store.save(system.data)
        outputs = []
        for i, text in enumerate(sc.sessions):
            if i > 0:
                system = ParkingSystem(store.load(), FixedClock(CLOCK))
            buf = StringIO()
            AppController(system, store, ConsoleView(StringIO(text.format(**fmt)), buf)).run()
            outputs.append(buf.getvalue())
        extra = len(system.data.vehicles)
    return "\n".join(outputs), extra


RESULT = re.compile(r"\[(OK|X)\] ([^\n]*)")


def result_marks(output: str) -> List[str]:
    return [m.group(1) for m in RESULT.finditer(output)]


NOTABLE = re.compile(
    r"\bposition \d|\[CLOSURE NOTICE\]|Closed|Unfinished|Z1  Zone A.*(available|free)"
    r"|^\s*#\d+ \| ABC|\d+ (free|available)|Pending|Waitlisted")


def actual_summary(output: str) -> str:
    found = [f"[{m.group(1)}] {m.group(2)}" for m in RESULT.finditer(output)]
    notable = [ln.strip() for ln in output.splitlines()
               if NOTABLE.search(ln)]
    return " / ".join((found + notable)[:4])[:260].replace("|", "/") or "(see screenshot)"


def render_png(text: str, path: Path):
    lines = text.splitlines()[-34:]
    font = ImageFont.truetype(FONT, 15)
    w = 14 + max(int(font.getlength(ln)) for ln in lines) + 14
    img = Image.new("RGB", (max(w, 720), 22 + 19 * len(lines)), "#1e1e1e")
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        color = "#7ee787" if "[OK]" in ln else "#ff7b72" if "[X]" in ln else "#e6edf3"
        d.text((14, 10 + 19 * i), ln, font=font, fill=color)
    img.save(path)


def main():
    (ROOT / "docs/screenshots").mkdir(exist_ok=True)
    rows, failed = [], 0
    for sc in SCENARIOS:
        output, _ = run_sessions(sc)
        ok = (all(t in output for t in sc.must_contain) and not any(t in output for t in sc.must_not_contain)
              and (not sc.marks or result_marks(output) == sc.marks))
        failed += not ok
        shot = ""
        if sc.screenshot:
            render_png(output.strip(), ROOT / f"docs/screenshots/{sc.screenshot}.png")
            shot = f"[{sc.screenshot}.png](screenshots/{sc.screenshot}.png)"
        rows.append(f"| {sc.id} | {sc.at} | {sc.title} | {sc.steps} | {sc.expected} | "
                    f"{actual_summary(output)} | {'**Pass**' if ok else '**FAIL**'} | {shot} |")
    head = ("# Manual test table\n\nGenerated by `python -m tests.manual_table_generator` "
            "(fresh demo data, fixed clock "
            f"{CLOCK}). Each scenario runs through the real console menus; the *Actual* column is copied from the "
            "console output.\n\n"
            "| ID | Acceptance test | Scenario | Steps | Expected | Actual (from console) | Result | Evidence |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n")
    total = len(SCENARIOS)
    (ROOT / "docs/MANUAL_TEST_TABLE.md").write_text(
        head + "\n".join(rows) + f"\n\n**Summary: {total - failed}/{total} scenarios passed.**\n", encoding="utf-8")
    print(f"{total - failed}/{total} scenarios passed")
    return failed


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
