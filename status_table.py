"""Show the queued files with a traffic light, the current step and overall progress."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from file_report import FileReport


class StatusTable:
    """A file list with one status row per queued item and a progress bar."""

    COLORS = {FileReport.WAITING: "#747974", FileReport.RUNNING: "#1f5f99", FileReport.OK: "#1e7d34", FileReport.WARNING: "#a86b00", FileReport.FAILED: "#c0261b"}

    def __init__(self, parent: tk.Widget, on_details: Callable[[int], None]) -> None:
        """Build the table; on_details receives the row number on double-click."""
        self.frame = ttk.Frame(parent, style="App.TFrame")
        self.progress = ttk.Progressbar(self.frame, maximum=1.0)
        self.progress.pack(side="bottom", fill="x", pady=(6, 0))
        self.tree = ttk.Treeview(self.frame, columns=("state", "name", "step"), show="headings", height=4)
        for column, title, width, stretch in (("state", "Status", 80, False), ("name", "Datei", 240, True), ("step", "Fortschritt", 250, True)):
            self.tree.heading(column, text=title, anchor="w")
            self.tree.column(column, width=width, minwidth=width // 2, stretch=stretch)
        for state, color in self.COLORS.items():
            self.tree.tag_configure(state, foreground=color)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(self.frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<Double-Button-1>", lambda event: self._open_details(event, on_details))

    def show(self, rows: list[tuple[str, FileReport]]) -> None:
        """Replace all rows with the given file names and reports."""
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for index, (name, report) in enumerate(rows):
            self.tree.insert("", "end", iid=str(index), values=(report.label, name, report.step), tags=(report.state,))
        self.tree.selection_set([item for item in selected if self.tree.exists(item)])

    def selected_indices(self) -> list[int]:
        """Return the row numbers of the selected files."""
        return [int(item) for item in self.tree.selection()]

    def set_progress(self, fraction: float) -> None:
        """Fill the progress bar, from 0 (nothing) to 1 (all done)."""
        self.progress.configure(value=fraction)

    def _open_details(self, event: tk.Event, on_details: Callable[[int], None]) -> None:
        """Report the double-clicked row, ignoring clicks on headings or empty space."""
        row = self.tree.identify_row(event.y)
        if row:
            on_details(int(row))
