"""Keep the Claude API key in the macOS keychain."""

from __future__ import annotations

import getpass
import os
import re
import subprocess


class ApiKeyStore:
    """Read, save and delete the API key without ever logging it."""

    SECURITY = "/usr/bin/security"
    SERVICE = "vitaud-transcrib-claude"
    ENVIRONMENT_VARIABLE = "ANTHROPIC_API_KEY"
    VALID_KEY = re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}")

    def __init__(self, service: str = SERVICE) -> None:
        """Store the name under which the keychain holds the key."""
        self.service = service

    def find(self) -> str | None:
        """Return the key from the keychain or the environment, else None."""
        return self.find_saved() or os.environ.get(self.ENVIRONMENT_VARIABLE, "").strip() or None

    def find_saved(self) -> str | None:
        """Return the key from the keychain, else None."""
        try:
            return self._run(["find-generic-password", "-s", self.service, "-w"]).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            return None

    def save(self, key: str) -> None:
        """Save or replace the key; raises ValueError for a malformed key and OSError if saving fails."""
        key = key.strip()
        if not self.VALID_KEY.fullmatch(key):
            raise ValueError("Das ist kein vollständiger Claude-API-Schlüssel. Er beginnt mit sk-ant-.")
        # Interactive mode reads the command from standard input, which keeps the key out of the process list.
        command = f'add-generic-password -U -a "{getpass.getuser()}" -s "{self.service}" -w "{key}"\n'
        try:
            self._run(["-i"], command)
        except subprocess.SubprocessError:
            # The original error is dropped on purpose, so that no traceback can contain the key.
            raise OSError("Der Schlüsselbund antwortet nicht.") from None
        if self.find_saved() != key:
            raise OSError("Der Schlüssel konnte nicht im Schlüsselbund gespeichert werden.")

    def delete(self) -> None:
        """Remove the key from the keychain; raises OSError if it is still there afterwards."""
        try:
            self._run(["delete-generic-password", "-s", self.service])
        except subprocess.SubprocessError as error:
            raise OSError("Der Schlüsselbund antwortet nicht.") from error
        if self.find_saved():
            raise OSError("Der Schlüssel konnte nicht gelöscht werden.")

    def _run(self, arguments: list[str], standard_input: str = "") -> subprocess.CompletedProcess[str]:
        """Run the keychain tool quietly; the time limit leaves room to unlock the keychain."""
        return subprocess.run([self.SECURITY, *arguments], input=standard_input, capture_output=True, text=True, timeout=60)
