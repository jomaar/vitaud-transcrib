"""Show the output of the command-line tools inside the application window."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class LogPanel:
    """A read-only, scrolling console with buttons to copy and clear it."""

    LINE_LIMIT = 5000

    def __init__(self, parent: tk.Widget) -> None:
        """Build the panel; the caller decides where to place its frame."""
        self.frame = ttk.Frame(parent, style="App.TFrame", padding=(0, 30, 24, 24))
        header = ttk.Frame(self.frame, style="App.TFrame")
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="Terminal-Ausgabe", style="Heading.TLabel").pack(side="left")
        ttk.Button(header, text="Leeren", command=self.clear, style="Secondary.TButton").pack(side="right")
        ttk.Button(header, text="Alles kopieren", command=self._copy, style="Secondary.TButton").pack(side="right", padx=(0, 8))
        scrollbar = ttk.Scrollbar(self.frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.text = tk.Text(self.frame, width=10, wrap="char", bg="#202321", fg="#e8e8e0", relief="flat", highlightthickness=0, padx=10, pady=10, font=("Menlo", 10), state="disabled", yscrollcommand=scrollbar.set)
        self.text.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=self.text.yview)

    def append(self, line: str) -> None:
        """Add a line and follow the output unless the user has scrolled up."""
        at_end = self.text.yview()[1] >= 0.999
        self.text.configure(state="normal")
        self.text.insert("end", f"{line}\n")
        self.text.delete("1.0", f"end-{self.LINE_LIMIT + 1}l")
        self.text.configure(state="disabled")
        if at_end:
            self.text.see("end")

    def show_line(self, content: str) -> None:
        """Scroll to the last line that contains the given text."""
        position = self.text.search(content, "end", backwards=True, stopindex="1.0")
        if position:
            self.text.yview(position)

    def clear(self) -> None:
        """Remove all lines."""
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    def _copy(self) -> None:
        """Put the whole log on the clipboard."""
        self.text.clipboard_clear()
        self.text.clipboard_append(self.text.get("1.0", "end-1c"))
