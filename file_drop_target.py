"""Accept files and links dragged onto application widgets."""

from __future__ import annotations

import plistlib
import tkinter as tk
from collections.abc import Callable
from pathlib import Path

from tkinterdnd2 import COPY, DND_FILES, DND_TEXT

from youtube_link import YouTubeLink


class FileDropTarget:
    """Forward dropped files and YouTube links to callbacks."""

    def __init__(self, on_files: Callable[[list[Path]], None], on_links: Callable[[list[YouTubeLink]], None]) -> None:
        """Remember the callbacks that receive files and links."""
        self.on_files = on_files
        self.on_links = on_links

    def register(self, widget: tk.Widget) -> None:
        """Turn a widget into a drop target for files and text."""
        widget.drop_target_register(DND_FILES, DND_TEXT)
        widget.dnd_bind("<<Drop>>", self._handle_drop)

    def _handle_drop(self, event) -> str:
        """Sort the dropped data into links or files and pass it on."""
        links = YouTubeLink.find_all(event.data)
        if not links:
            paths = [Path(item) for item in event.widget.tk.splitlist(event.data)]
            for path in paths:
                links += self._links_in_shortcut(path)
        if links:
            self.on_links(links)
        else:
            self.on_files(paths)
        return COPY

    def _links_in_shortcut(self, path: Path) -> list[YouTubeLink]:
        """Read the link from a .webloc file, which browsers may drop instead of text."""
        if path.suffix.lower() != ".webloc":
            return []
        try:
            with path.open("rb") as handle:
                return YouTubeLink.find_all(plistlib.load(handle).get("URL", ""))
        except (OSError, plistlib.InvalidFileException):
            return []
