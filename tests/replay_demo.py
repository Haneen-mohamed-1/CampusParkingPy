"""Replay the original scenario using a fixed date and isolated temporary data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import StringIO

from parking.controllers.app_controller import AppController
from parking.controllers.parking_system import ParkingSystem
from parking.storage.data_store import JsonDataStore
from parking.storage.sample_data import create_sample_data
from parking.utils.clock import FixedClock
from parking.views.console_view import ConsoleView


def main():
    script = Path(__file__).resolve().parents[1] / "docs/manual_test_input.txt"
    clock = FixedClock("2026-12-19 01:00:00")
    print("REPLAY: simulated clock 2026-12-19 01:00:00; fresh temporary JSON storage")
    with TemporaryDirectory() as folder:
        store = JsonDataStore(folder)
        store.save(create_sample_data())
        system = ParkingSystem(store.load(), clock)
        AppController(system, store, ConsoleView(StringIO(script.read_text()))).run()
        print("\n=== RESTART AND RELOAD ===")
        restarted = ParkingSystem(store.load(), clock)
        AppController(restarted, store, ConsoleView(StringIO("D3\n3\n0\n0\n"))).run()


if __name__ == "__main__":
    main()
