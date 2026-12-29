"""Choose transcript paths that do not overwrite existing files."""

from __future__ import annotations

from itertools import count
from pathlib import Path


class OutputPathResolver:
    """Find a free output path next to a source file."""

    def resolve(self, source: Path, extension: str) -> Path:
        """Return the transcript path, numbered if the plain name is taken."""
        candidate = source.parent / f"{source.stem}.{extension}"
        for number in count(2):
            if not candidate.exists():
                return candidate
            candidate = source.parent / f"{source.stem} ({number}).{extension}"
