"""Run command-line tools and report their output while they are running."""

from __future__ import annotations

import re
import shlex
import subprocess
import threading
from collections.abc import Callable


class CommandRunner:
    """Run a command like subprocess.run, forwarding every output line to a listener."""

    ANSI_CODES = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
    ARGUMENT_LIMIT = 200
    PROBLEMS = re.compile(r"\bwarning\b|\berror\b|\bfailed\b|misdetection|deprecated", re.IGNORECASE)

    def __init__(self, listener: Callable[[str], None], problem_listener: Callable[[str], None]) -> None:
        """Store the functions that receive log lines and problems; both must be thread-safe."""
        self.listener = listener
        self.problem_listener = problem_listener

    def log(self, message: str) -> None:
        """Send a message of the application itself to the listener."""
        self.listener(message)

    def warn(self, message: str) -> None:
        """Log a message and report it as a problem of the current file."""
        self.log(message)
        self.problem_listener(message)

    def run(self, command: list[str], *, environment: dict[str, str] | None = None, timeout: float | None = None, show_output: bool = True, report_problems: bool = True) -> str:
        """Run the command and return its standard output.

        Error output is always forwarded; standard output only if show_output is set.
        Warning and error lines are also reported as problems if report_problems is set.
        Raises CalledProcessError (with stderr) or TimeoutExpired like subprocess.run.
        """
        self.log(f"$ {self._display(command)}")
        output: list[str] = []
        errors: list[str] = []
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=environment) as process:
            readers = [
                threading.Thread(target=self._forward, args=(process.stdout, output, show_output, False), daemon=True),
                threading.Thread(target=self._forward, args=(process.stderr, errors, True, report_problems), daemon=True),
            ]
            for reader in readers:
                reader.start()
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                self.log(f"Abgebrochen: keine Antwort nach {timeout:.0f} Sekunden")
                raise
            for reader in readers:
                reader.join()
        if process.returncode:
            self.log(f"Befehl fehlgeschlagen (Exit-Code {process.returncode})")
            raise subprocess.CalledProcessError(process.returncode, command, "".join(output), "".join(errors))
        return "".join(output)

    def _forward(self, stream, collected: list[str], show: bool, detect: bool) -> None:
        """Collect a stream line by line and pass visible lines to the listener."""
        for line in stream:
            collected.append(line)
            visible = self.ANSI_CODES.sub("", line).rstrip()
            if show and visible:
                if detect and self.PROBLEMS.search(visible):
                    self.warn(visible)
                else:
                    self.log(visible)

    def _display(self, command: list[str]) -> str:
        """Return the command as shell text, shortening very long arguments such as prompts."""
        limit = self.ARGUMENT_LIMIT
        return shlex.join(argument if len(argument) <= limit else f"{argument[:limit]}…" for argument in command)
