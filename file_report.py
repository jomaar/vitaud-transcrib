"""Keep track of how the processing of one queued file went."""

from __future__ import annotations


class FileReport:
    """Hold the traffic-light state, current step and problems of one file."""

    WAITING = "waiting"
    RUNNING = "running"
    OK = "ok"
    WARNING = "warning"
    FAILED = "failed"
    LABELS = {WAITING: "○ Wartet", RUNNING: "▶ Läuft", OK: "● OK", WARNING: "● Prüfen", FAILED: "● Fehler"}

    def __init__(self) -> None:
        """Start in the waiting state without any problems."""
        self.state = self.WAITING
        self.step = ""
        self.step_name = ""
        self.fraction = 0.0
        self.problems: list[str] = []

    @property
    def label(self) -> str:
        """Return the traffic-light text shown in the table."""
        return self.LABELS[self.state]

    def start_step(self, name: str, number: int, total: int) -> None:
        """Record that a processing step has begun."""
        self.state = self.RUNNING
        self.step_name = name
        self.step = f"Schritt {number}/{total}: {name}"
        self.fraction = (number - 1) / total

    def add_problem(self, message: str) -> None:
        """Remember a warning or error line, ignoring repetitions."""
        if message not in self.problems:
            self.problems.append(message)

    def succeed(self) -> None:
        """Finish green, or yellow if anything was reported on the way."""
        self.state = self.WARNING if self.problems else self.OK
        self.step = f"Fertig, {len(self.problems)} Hinweis(e)" if self.problems else "Fertig"
        self.fraction = 1.0

    def fail(self, reason: str) -> None:
        """Finish red and keep the reason as the first problem."""
        self.state = self.FAILED
        self.step = f"Abgebrochen bei: {self.step_name}"
        self.fraction = 1.0
        if reason in self.problems:
            self.problems.remove(reason)
        self.problems.insert(0, reason)
