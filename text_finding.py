"""Describe one difference between a transcript and its Markdown version."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TextFinding:
    """One place where the Markdown does not say what the transcript says."""

    MISSING = "Fehlt"
    ADDED = "Hinzugefügt"
    REPLACED = "Ersetzt"
    REPETITION = "Wiederholung entfernt"
    QUESTION = "Aussage wurde zur Frage"

    kind: str
    context: str
    original: str
    changed: str
    severe: bool = False

    def describe(self) -> str:
        """Return the finding as one line for the log, the app and the command line."""
        prefix = f"{self.kind}: … {self.context}".rstrip()
        if self.kind in (self.MISSING, self.REPETITION):
            return f"{prefix} [{self._shorten(self.original)}]"
        if self.kind in (self.ADDED, self.QUESTION):
            return f"{prefix} [{self._shorten(self.changed)}]"
        return f"{prefix} [{self._shorten(self.original)} → {self._shorten(self.changed)}]"

    def _shorten(self, text: str) -> str:
        """Limit very long passages so that the finding stays readable."""
        return text if len(text) <= 160 else f"{text[:160]}…"
