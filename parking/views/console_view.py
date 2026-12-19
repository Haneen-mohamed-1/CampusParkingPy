"""The View in MVC: it only reads from the keyboard and prints to the screen.

It knows nothing about permits or zones.
"""
import sys
from io import StringIO
from parking.utils.result import Result
from typing import List, Optional


class InputEnded(Exception):
    """End an incomplete console action without submitting partial input."""


class ConsoleView:
    """All console input and output; contains no business rules."""
    def __init__(self, input_stream: Optional[StringIO] = None, output_stream: Optional[StringIO] = None) -> None:
        self._in = sys.stdin if input_stream is None else input_stream
        self._out = sys.stdout if output_stream is None else output_stream
        self.input_ended = False  # True when there is no more input (e.g. end of a test script)

    def title(self, text: str) -> None:
        self._out.write("\n" + "=" * 62 + "\n")
        self._out.write(f"  {text}\n" + "=" * 62 + "\n")

    def line(self, text: str = "") -> None:
        self._out.write(text + "\n")

    def result(self, result: Result) -> None:
        mark = "[OK]" if result.ok else "[X]"
        self._out.write(f"  {mark} {result.message}\n")

    def menu(self, heading: str, options: List[str]) -> None:
        """Options are numbered 1..n, and 0 always means back / sign out."""
        self.title(heading)
        for number, option in enumerate(options, start=1):
            self._out.write(f"  {number}) {option}\n")
        self._out.write("  0) Back / Sign out\n")

    def ask_text(self, prompt: str) -> str:
        self._out.write(prompt + ": ")
        self._out.flush()
        text = self._in.readline()
        if text == "":
            self.input_ended = True
            raise InputEnded()
        return text.strip()

    def ask_number(self, prompt: str) -> int:
        """Keeps asking until a whole number is typed."""
        while True:
            text = self.ask_text(prompt)
            try:
                return int(text.strip())
            except ValueError:
                self._out.write("  Please type a whole number.\n")

    def ask_yes_no(self, prompt: str):
        while True:
            answer = self.ask_text(prompt + " (y/n)").lower()
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            self.line("  Please enter y or n.")
