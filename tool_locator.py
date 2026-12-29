"""Locate the external command-line tools used by the application."""

from __future__ import annotations

import os
import shutil


class ToolLocator:
    """Find executables, including when the app is started from Finder."""

    FALLBACK_DIRECTORIES = ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.lmstudio/bin"))

    def find(self, name: str) -> str | None:
        """Return the path of a tool from PATH or a Homebrew folder, else None."""
        return shutil.which(name, path=self.search_path())

    def search_path(self) -> str:
        """Return PATH extended by the Homebrew folders."""
        return os.pathsep.join((os.environ.get("PATH", os.defpath), *self.FALLBACK_DIRECTORIES))
