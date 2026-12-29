"""Show folders and files in the macOS Finder."""

from __future__ import annotations

import subprocess
from pathlib import Path


class FinderWindow:
    """Open Finder windows through the macOS open command."""

    def open_folder(self, folder: Path) -> None:
        """Open a folder in Finder."""
        subprocess.run(["/usr/bin/open", str(folder)], check=False)

    def reveal(self, file: Path) -> None:
        """Open the folder of a file in Finder and select the file."""
        subprocess.run(["/usr/bin/open", "-R", str(file)], check=False)
