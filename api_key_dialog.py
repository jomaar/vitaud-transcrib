"""Ask for the Claude API key in a small window."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from api_key_store import ApiKeyStore


class ApiKeyDialog:
    """Let the user save, replace or delete the API key."""

    def __init__(self, parent: tk.Toplevel, store: ApiKeyStore) -> None:
        """Build the window on top of its parent."""
        self.parent = parent
        self.store = store
        self.key = tk.StringVar(parent)
        saved = store.find_saved() is not None
        self.window = tk.Toplevel(parent)
        self.window.title("Claude-API-Schlüssel")
        self.window.resizable(False, False)
        self.window.configure(bg="#fbfaf6")
        self.window.transient(parent)
        content = ttk.Frame(self.window, style="Panel.TFrame", padding=28)
        content.pack(fill="both", expand=True)
        ttk.Label(content, text="Claude-API-Schlüssel", style="Panel.TLabel").pack(anchor="w", pady=(0, 7))
        state = "Es ist ein Schlüssel gespeichert. Ein neuer ersetzt ihn." if saved else "Es ist noch kein Schlüssel gespeichert."
        explanation = f"{state} Du erstellst ihn auf platform.claude.com. Er wird nur im macOS-Schlüsselbund abgelegt."
        ttk.Label(content, text=explanation, style="PanelMeta.TLabel", wraplength=420, justify="left").pack(anchor="w", pady=(0, 16))
        entry = ttk.Entry(content, textvariable=self.key, show="•", width=48)
        entry.pack(fill="x", pady=(0, 20))
        buttons = ttk.Frame(content, style="Panel.TFrame")
        buttons.pack(fill="x")
        if saved:
            ttk.Button(buttons, text="Löschen", command=self._delete, style="Secondary.TButton").pack(side="left")
        ttk.Button(buttons, text="Speichern", command=self._save, style="Primary.TButton").pack(side="right")
        ttk.Button(buttons, text="Abbrechen", command=self.window.destroy, style="Secondary.TButton").pack(side="right", padx=8)
        self.window.bind("<Return>", lambda _event: self._save())
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        entry.focus_set()

    def show(self) -> None:
        """Wait until the window is closed, then give control back to the parent."""
        self.window.grab_set()
        self.parent.wait_window(self.window)
        self.key.set("")
        if self.parent.winfo_exists():
            self.parent.grab_set()

    def _save(self) -> None:
        """Save the entered key and close, or explain what is wrong with it."""
        try:
            self.store.save(self.key.get())
        except (OSError, ValueError) as error:
            messagebox.showerror("Schlüssel nicht gespeichert", str(error), parent=self.window)
            return
        self.window.destroy()

    def _delete(self) -> None:
        """Delete the saved key after confirmation."""
        if not messagebox.askyesno("Schlüssel löschen", "Den gespeicherten Schlüssel aus dem Schlüsselbund löschen?", parent=self.window):
            return
        try:
            self.store.delete()
        except OSError as error:
            messagebox.showerror("Schlüssel nicht gelöscht", str(error), parent=self.window)
            return
        self.window.destroy()
