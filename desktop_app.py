#!/usr/bin/env python3
"""Native macOS desktop application for local audio transcription."""

from __future__ import annotations

import os
import queue
import shutil
import subprocess
import tempfile
import threading
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tkinterdnd2 import TkinterDnD

from api_key_dialog import ApiKeyDialog
from api_key_store import ApiKeyStore
from claude_client import ClaudeClient
from command_runner import CommandRunner
from file_drop_target import FileDropTarget
from file_report import FileReport
from finder_window import FinderWindow
from lm_studio_client import LmStudioClient
from log_panel import LogPanel
from markdown_formatter import MarkdownFormatter
from output_path_resolver import OutputPathResolver
from status_table import StatusTable
from tool_locator import ToolLocator
from youtube_archive import YouTubeArchive
from youtube_downloader import YouTubeDownloader
from youtube_link import YouTubeLink


class TranscribApp:
    """Manage the Vitaud Transcrib desktop interface and local processes."""

    LANGUAGES = {
        "Deutsch": "de",
        "English": "en",
        "Français": "fr",
        "Español": "es",
        "Italiano": "it",
        "Nederlands": "nl",
        "Português": "pt",
        "日本語": "ja",
        "中文": "zh",
        "Automatisch erkennen": "auto",
    }
    FORMATS = {"TXT — Klartext": "txt", "SRT — Untertitel": "srt", "VTT — Web-Untertitel": "vtt", "MD — Markdown": "md"}
    LOG_WIDTH = 540
    HINTS_LIMIT = 500
    AUDIO_EXTENSIONS = {".opus", ".mp3", ".mp4", ".wav", ".m4a", ".aac", ".flac", ".ogg"}

    def __init__(self, root: tk.Tk) -> None:
        """Build the application window and initialize its state."""
        self.root = root
        self.root.title("Vitaud Transcrib")
        self.root.geometry("900x720")
        self.root.minsize(900, 720)
        self.root.configure(bg="#f3f1ea")
        self.files: list[Path | YouTubeLink] = []
        self.link_output_directory = Path.home() / "Downloads"
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.model_path = tk.StringVar(value="~/whisper-models/ggml-large-v3-turbo.bin")
        self.language = tk.StringVar(value="Deutsch")
        self.output_format = tk.StringVar(value="TXT — Klartext")
        self.convert_audio = tk.BooleanVar(value=True)
        self.language_model = tk.StringVar(value="gemma-4-26b-a4b-it-qat-mlx")
        self.hints = tk.StringVar()
        self.api_key_store = ApiKeyStore()
        self.status = tk.StringVar(value="Noch keine Dateien ausgewählt")
        self.busy = False
        self.last_transcript: Path | None = None
        self.finder = FinderWindow()
        self.runner = CommandRunner(lambda line: self.events.put(("log", line)), lambda line: self.events.put(("problem", line)))
        self.reports: dict[Path | YouTubeLink, FileReport] = {}
        self.batch: list[Path | YouTubeLink] = []
        self.current: Path | YouTubeLink | None = None
        self.log_visible = False
        self._setup_styles()
        self._build_interface()
        self.root.bind("<Command-v>", lambda _event: self._paste_links())
        self.root.after(100, self._poll_events)

    def _setup_styles(self) -> None:
        """Configure the restrained utility-style ttk theme."""
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("App.TFrame", background="#f3f1ea")
        style.configure("Panel.TFrame", background="#fbfaf6")
        style.configure("Title.TLabel", background="#f3f1ea", foreground="#202321", font=("Helvetica", 48, "bold"))
        style.configure("Subtitle.TLabel", background="#f3f1ea", foreground="#747974", font=("Helvetica", 14))
        style.configure("Heading.TLabel", background="#f3f1ea", foreground="#202321", font=("Helvetica", 20, "bold"))
        style.configure("Meta.TLabel", background="#f3f1ea", foreground="#747974", font=("Menlo", 10))
        style.configure("Panel.TLabel", background="#fbfaf6", foreground="#202321", font=("Helvetica", 15, "bold"))
        style.configure("PanelMeta.TLabel", background="#fbfaf6", foreground="#747974", font=("Helvetica", 11))
        style.configure("Primary.TButton", background="#d5f45b", foreground="#202321", font=("Helvetica", 12, "bold"), padding=(18, 11))
        style.map("Primary.TButton", background=[("active", "#e2ff76"), ("disabled", "#d8d8d0")])
        style.configure("Secondary.TButton", background="#fbfaf6", foreground="#202321", font=("Helvetica", 11), padding=(14, 9))
        style.configure("TEntry", padding=8, fieldbackground="#f3f1ea")
        style.configure("TCombobox", padding=6, fieldbackground="#f3f1ea")
        style.configure("TLabelframe", background="#fbfaf6")
        style.configure("TLabelframe.Label", background="#fbfaf6", foreground="#747974", font=("Menlo", 9))

    def _build_interface(self) -> None:
        """Create the main window controls."""
        self.log_panel = LogPanel(self.root)
        outer = ttk.Frame(self.root, style="App.TFrame", padding=(44, 30, 44, 24))
        outer.pack(side="left", fill="both", expand=True)
        self.outer = outer
        header = ttk.Frame(outer, style="App.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="vitaud/transcrib", style="Heading.TLabel").pack(side="left")
        ttk.Label(header, text="●  LOKAL VERBUNDEN  /  WHISPER.CPP", style="Meta.TLabel").pack(side="right", pady=6)
        ttk.Separator(outer).pack(fill="x", pady=(18, 30))

        ttk.Label(outer, text="Deine Stimme.\nDein Text.", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Transkribiere Audio lokal auf deinem Mac. Privat, schnell und ohne Upload.", style="Subtitle.TLabel").pack(anchor="w", pady=(12, 30))

        heading = ttk.Frame(outer, style="App.TFrame")
        heading.pack(fill="x", pady=(0, 10))
        ttk.Label(heading, text="Datei auswählen", style="Heading.TLabel").pack(side="left")
        ttk.Label(heading, text="OPUS · MP3 · MP4 · WAV · M4A", style="Meta.TLabel").pack(side="right", pady=7)

        panel = ttk.Frame(outer, style="Panel.TFrame", padding=24)
        panel.pack(fill="both", expand=True)
        self.drop_label = tk.Label(panel, text="+\n\nAudio oder YouTube-Link hier ablegen", bg="#fbfaf6", fg="#202321", font=("Helvetica", 19, "bold"), cursor="hand2")
        self.drop_label.pack(fill="both", expand=True, pady=(0, 16))
        self.drop_label.bind("<Button-1>", lambda _event: self._choose_files())
        self.drop_label.bind("<Double-Button-1>", lambda _event: self._choose_files())
        ttk.Label(panel, text="oder Datei durchsuchen  ·  Link auch mit ⌘V  ·  Transkription läuft lokal.", style="PanelMeta.TLabel").pack()

        self.table = StatusTable(outer, self._show_details)
        self.table.frame.pack(fill="both", expand=True, pady=(18, 0))

        drop_target = FileDropTarget(self._add_files, self._add_links)
        for widget in (panel, *panel.winfo_children(), self.table.tree):
            drop_target.register(widget)

        actions = ttk.Frame(outer, style="App.TFrame")
        actions.pack(fill="x", pady=(15, 0))
        ttk.Label(actions, textvariable=self.status, style="Meta.TLabel").pack(side="left")
        ttk.Button(actions, text="Dateien auswählen", command=self._choose_files, style="Secondary.TButton").pack(side="left", padx=16)
        self.remove_button = ttk.Button(actions, text="Aus Liste entfernen", command=self._remove_selected, style="Secondary.TButton")
        self.remove_button.pack(side="left")
        self.start_button = ttk.Button(actions, text="Transkription starten  ↗", command=self._open_settings, style="Primary.TButton", state="disabled")
        self.start_button.pack(side="right")
        footer = ttk.Frame(outer, style="App.TFrame")
        footer.pack(fill="x", pady=(15, 0))
        ttk.Label(footer, text="Lokal · Präzise · Flexibel", style="Meta.TLabel").pack(side="left")
        ttk.Button(footer, text="Transkript im Finder zeigen", command=self._show_transcript, style="Secondary.TButton").pack(side="right")
        ttk.Button(footer, text="Downloads öffnen", command=self._open_downloads, style="Secondary.TButton").pack(side="right", padx=(0, 8))
        ttk.Button(footer, text="Terminal-Ausgabe", command=self._toggle_log, style="Secondary.TButton").pack(side="right", padx=(0, 8))

    def _toggle_log(self) -> None:
        """Show or hide the terminal output beside the main content."""
        if self.log_visible:
            self._hide_log()
        else:
            self._show_log()

    def _show_log(self) -> None:
        """Widen the window and place the terminal output on the right."""
        if self.log_visible:
            return
        self.log_visible = True
        width = min(self.root.winfo_width() + self.LOG_WIDTH, self.root.winfo_screenwidth())
        left = max(0, min(self.root.winfo_x(), self.root.winfo_screenwidth() - width))
        self.outer.pack_configure(expand=False)
        self.log_panel.frame.pack(side="left", fill="both", expand=True)
        self.root.geometry(f"{width}x{self.root.winfo_height()}+{left}+{self.root.winfo_y()}")

    def _hide_log(self) -> None:
        """Remove the terminal output and restore the narrower window."""
        self.log_visible = False
        width = max(self.root.winfo_width() - self.LOG_WIDTH, self.root.minsize()[0])
        self.log_panel.frame.pack_forget()
        self.outer.pack_configure(expand=True)
        self.root.geometry(f"{width}x{self.root.winfo_height()}")

    def _choose_files(self) -> None:
        """Open a native multi-file audio picker."""
        selected = filedialog.askopenfilenames(title="Audiodateien auswählen", filetypes=[("Audio- und Videodateien", "*.opus *.mp3 *.mp4 *.wav *.m4a *.aac *.flac *.ogg"), ("Alle Dateien", "*")])
        self._add_files([Path(item) for item in selected])

    def _add_files(self, paths: list[Path]) -> None:
        """Queue supported audio files, skipping duplicates."""
        for path in paths:
            if path.suffix.lower() in self.AUDIO_EXTENSIONS and path not in self.files:
                self.files.append(path)
        self._render_files()

    def _add_links(self, links: list[YouTubeLink]) -> None:
        """Queue YouTube videos, skipping duplicates."""
        for link in links:
            if link not in self.files:
                self.files.append(link)
        self._render_files()

    def _paste_links(self) -> None:
        """Queue the YouTube links found on the clipboard."""
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return
        links = YouTubeLink.find_all(text)
        if links:
            self._add_links(links)

    def _open_downloads(self) -> None:
        """Open the folder that receives YouTube downloads."""
        self.finder.open_folder(self.link_output_directory)

    def _show_transcript(self) -> None:
        """Reveal the latest transcript, or open the folder where the next one will go."""
        if self.last_transcript and self.last_transcript.exists():
            self.finder.reveal(self.last_transcript)
            return
        first = self.files[0] if self.files else None
        self.finder.open_folder(first.parent if isinstance(first, Path) else self.link_output_directory)

    def _remove_selected(self) -> None:
        """Remove the selected queue item."""
        for index in sorted(self.table.selected_indices(), reverse=True):
            self.reports.pop(self.files.pop(index), None)
        self._render_files()

    def _render_files(self) -> None:
        """Refresh the queue and its action state."""
        self._render_table()
        count = len(self.files)
        self.status.set(f"{count} {'Datei' if count == 1 else 'Dateien'} bereit" if count else "Noch keine Dateien ausgewählt")
        self.start_button.configure(state="normal" if count and not self.busy else "disabled")
        self.remove_button.configure(state="normal" if count and not self.busy else "disabled")
        self.drop_label.configure(text="+\n\nWeitere Audiodatei auswählen" if count else "+\n\nAudio oder YouTube-Link hier ablegen")

    def _render_table(self) -> None:
        """Refresh the traffic lights and the overall progress."""
        self.table.show([(item.name, self.reports.setdefault(item, FileReport())) for item in self.files])
        batch = [self.reports[item] for item in self.batch if item in self.reports]
        self.table.set_progress(sum(report.fraction for report in batch) / len(batch) if batch else 0)

    def _show_details(self, index: int) -> None:
        """Show the problems of one file and jump to its part of the log."""
        item = self.files[index]
        report = self.reports[item]
        self._show_log()
        self.log_panel.show_line(f"===== {item.name} =====")
        shown = "\n\n".join(report.problems[:10]) or "Keine Warnungen oder Fehler."
        if len(report.problems) > 10:
            shown += f"\n\n… und {len(report.problems) - 10} weitere in der Terminal-Ausgabe."
        messagebox.showinfo(item.name, f"{report.label}  ·  {report.step or 'noch nicht verarbeitet'}\n\n{shown}", parent=self.root)

    def _summarize(self) -> str:
        """Return how many files of the last run ended green, yellow and red."""
        states = [self.reports[item].state for item in self.batch if item in self.reports]
        return f"{states.count(FileReport.OK)} OK · {states.count(FileReport.WARNING)} prüfen · {states.count(FileReport.FAILED)} Fehler"

    def _open_settings(self) -> None:
        """Open the language and output settings dialog."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Transkription vorbereiten")
        dialog.geometry("570x690")
        dialog.resizable(False, False)
        dialog.configure(bg="#fbfaf6")
        dialog.transient(self.root)
        dialog.grab_set()
        content = ttk.Frame(dialog, style="Panel.TFrame", padding=28)
        content.pack(fill="both", expand=True)
        ttk.Label(content, text="03  /  VERARBEITUNG", style="PanelMeta.TLabel").pack(anchor="w")
        ttk.Label(content, text="Transkription vorbereiten", style="Panel.TLabel").pack(anchor="w", pady=(30, 7))
        ttk.Label(content, text="Wähle die Sprache der Aufnahme und das gewünschte Ausgabeformat.", style="PanelMeta.TLabel", wraplength=490).pack(anchor="w", pady=(0, 22))

        ttk.Label(content, text="SPRACHE DER AUFNAHME", style="PanelMeta.TLabel").pack(anchor="w")
        language_box = ttk.Combobox(content, textvariable=self.language, values=list(self.LANGUAGES), state="readonly")
        language_box.pack(fill="x", pady=(5, 16))
        language_box.bind("<<ComboboxSelected>>", lambda _event: refresh_preview())
        ttk.Label(content, text="WHISPER-MODELL", style="PanelMeta.TLabel").pack(anchor="w")
        model_entry = ttk.Entry(content, textvariable=self.model_path)
        model_entry.pack(fill="x", pady=(5, 16))
        ttk.Label(content, text="NAMEN UND THEMA (OPTIONAL, GILT FÜR ALLE DATEIEN)", style="PanelMeta.TLabel").pack(anchor="w")
        hints_entry = ttk.Entry(content, textvariable=self.hints)
        hints_entry.pack(fill="x", pady=(5, 16))
        ttk.Label(content, text="AUSGABEFORMAT", style="PanelMeta.TLabel").pack(anchor="w")
        format_box = ttk.Combobox(content, textvariable=self.output_format, values=list(self.FORMATS), state="readonly")
        format_box.pack(fill="x", pady=(5, 16))
        ttk.Label(content, text="SPRACHMODELL (NUR FÜR MARKDOWN; CLAUDE SENDET DEN TEXT IN DIE CLOUD)", style="PanelMeta.TLabel").pack(anchor="w")
        ttk.Combobox(content, textvariable=self.language_model, values=[*self._language_models(), *ClaudeClient.MODELS], state="readonly").pack(fill="x", pady=(5, 12))
        preview = tk.StringVar()

        def refresh_preview() -> None:
            """Refresh the command preview as settings change."""
            preview.set(self._command_preview())

        ttk.Checkbutton(content, text="Audio automatisch in 16-kHz-Mono-WAV umwandeln", variable=self.convert_audio, command=refresh_preview).pack(anchor="w")
        ttk.Label(content, textvariable=preview, background="#202321", foreground="#d5f45b", padding=12, wraplength=470, justify="left", font=("Menlo", 9)).pack(fill="x", pady=(18, 18))
        buttons = ttk.Frame(content, style="Panel.TFrame")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="API-Schlüssel ändern", command=lambda: ApiKeyDialog(dialog, self.api_key_store).show(), style="Secondary.TButton").pack(side="left")
        ttk.Button(buttons, text="Abbrechen", command=dialog.destroy, style="Secondary.TButton").pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Befehle ausführen  ↗", command=lambda: self._start_transcription(dialog), style="Primary.TButton").pack(side="right")

        format_box.bind("<<ComboboxSelected>>", lambda _event: refresh_preview())
        model_entry.bind("<KeyRelease>", lambda _event: refresh_preview())
        hints_entry.bind("<KeyRelease>", lambda _event: refresh_preview())
        refresh_preview()

    def _language_models(self) -> list[str]:
        """Return the models LM Studio offers, or an empty list if unavailable."""
        executable = ToolLocator().find("lms")
        if not executable:
            return []
        try:
            return LmStudioClient(executable, self.runner).list_models()
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.runner.log(f"LM-Studio-Modelle konnten nicht gelesen werden: {error}")
            return []

    def _hint_arguments(self) -> list[str]:
        """Return the whisper-cli options that pass on names and topic for the whole recording."""
        hints = self.hints.get().strip()
        return ["--prompt", hints, "--carry-initial-prompt"] if hints else []

    def _command_preview(self) -> str:
        """Return a shell-like preview for the first queued file."""
        if not self.files:
            return "Keine Datei ausgewählt"
        source = str(self.files[0])
        language = self.LANGUAGES[self.language.get()]
        output_flag = {"txt": "-otxt", "srt": "-osrt", "vtt": "-ovtt", "md": "-otxt"}[self.FORMATS[self.output_format.get()]]
        if self.hints.get().strip():
            output_flag += " --prompt …"
        if isinstance(self.files[0], YouTubeLink):
            return f"yt-dlp {self.files[0].url}  &&  whisper-cli -m {self.model_path.get()} -l {language} {output_flag}"
        if self.convert_audio.get():
            return f"ffmpeg ...  &&  whisper-cli -m {self.model_path.get()} -f /tmp/aufnahme.wav -l {language} {output_flag}"
        return f"whisper-cli -m {self.model_path.get()} -f {source} -l {language} {output_flag}"

    def _start_transcription(self, dialog: tk.Toplevel) -> None:
        """Validate local tools and launch transcription in a worker thread."""
        if len(self.hints.get().strip()) > self.HINTS_LIMIT:
            messagebox.showerror("Zu viele Namen", f"Whisper kann nur kurze Hinweise nutzen. Bitte höchstens {self.HINTS_LIMIT} Zeichen eingeben.", parent=dialog)
            return
        locator = ToolLocator()
        whisper = locator.find("whisper-cli")
        ffmpeg = locator.find("ffmpeg")
        if not whisper:
            messagebox.showerror("whisper-cli nicht gefunden", "Installiere whisper.cpp und stelle sicher, dass whisper-cli im PATH liegt.", parent=dialog)
            return
        if self.convert_audio.get() and not ffmpeg:
            messagebox.showerror("FFmpeg nicht gefunden", "FFmpeg wird für die automatische Audio-Vorbereitung benötigt.", parent=dialog)
            return
        downloader = None
        if any(isinstance(item, YouTubeLink) for item in self.files):
            yt_dlp = locator.find("yt-dlp")
            if not yt_dlp or not ffmpeg and not locator.find("ffmpeg"):
                messagebox.showerror("yt-dlp oder FFmpeg nicht gefunden", "Für YouTube-Links: brew install yt-dlp ffmpeg", parent=dialog)
                return
            downloader = YouTubeDownloader(yt_dlp, locator.search_path(), self.runner)
        formatter = None
        if self.FORMATS[self.output_format.get()] == "md":
            client = self._create_language_client(locator, dialog)
            if not client:
                return
            formatter = MarkdownFormatter(client, self.hints.get().strip())
        dialog.destroy()
        self.busy = True
        self.batch = list(self.files)
        self.reports = {item: FileReport() for item in self.batch}
        self._render_files()
        self._show_log()
        threading.Thread(target=self._run_transcription, args=(whisper, ffmpeg, downloader, formatter), daemon=True).start()

    def _create_language_client(self, locator: ToolLocator, dialog: tk.Toplevel) -> LmStudioClient | ClaudeClient | None:
        """Return the client for the chosen language model, asking for a missing API key, or return None."""
        if self.language_model.get() in ClaudeClient.MODELS:
            if not self.api_key_store.find():
                ApiKeyDialog(dialog, self.api_key_store).show()
            api_key = self.api_key_store.find()
            return ClaudeClient(api_key, self.runner) if api_key else None
        lms = locator.find("lms")
        if lms:
            return LmStudioClient(lms, self.runner)
        messagebox.showerror("LM Studio nicht gefunden", "Für Markdown mit einem lokalen Modell wird LM Studio mit dem Befehl lms benötigt.", parent=dialog)
        return None

    def _run_transcription(self, whisper: str, ffmpeg: str | None, downloader: YouTubeDownloader | None = None, formatter: MarkdownFormatter | None = None) -> None:
        """Transcribe each queued file and send progress back to the UI."""
        language = self.LANGUAGES[self.language.get()]
        output_flag = {"txt": "-otxt", "srt": "-osrt", "vtt": "-ovtt", "md": "-otxt"}[self.FORMATS[self.output_format.get()]]
        model = os.path.expanduser(self.model_path.get())
        extension = self.FORMATS[self.output_format.get()]
        hint_arguments = self._hint_arguments()
        hints = self.hints.get().strip()
        resolver = OutputPathResolver()
        archive = YouTubeArchive(self.link_output_directory, self.runner.log)
        renamed: list[str] = []
        for index, source in enumerate(self.batch):
            item = source
            total = 1 + isinstance(item, YouTubeLink) + self.convert_audio.get() + bool(formatter)
            steps = iter(range(1, total + 1))

            def report_step(name: str) -> None:
                """Tell the UI which step of the current file starts now."""
                self.events.put(("step", (name, next(steps), total)))

            def skip_step(reason: str) -> None:
                """Count a step as done and log why it was not needed."""
                next(steps)
                self.runner.log(f"Übersprungen: {reason}")

            self.events.put(("begin", item))
            self.runner.log(f"===== {item.name} =====")
            self.events.put(("status", f"Verarbeite {index + 1} von {len(self.batch)}: {source.name}"))
            temporary_wav: str | None = None
            download_directory: tempfile.TemporaryDirectory | None = None
            try:
                output_source = source
                transcript: Path | None = None
                existing_wav: Path | None = None
                if isinstance(item, YouTubeLink):
                    self.events.put(("status", f"Suche vorhandene Dateien {index + 1} von {len(self.batch)}"))
                    audio = archive.find_audio_path(item, lambda: downloader.find_title(item))
                    if audio:
                        if formatter:
                            transcript = archive.find_transcript(item, audio, language, model, hints)
                        existing_wav = archive.find_wav(audio)
                    if audio and (transcript or existing_wav or archive.has_content(audio)):
                        skip_step(f"Download, verwende {(transcript or existing_wav or audio).name}")
                        source = audio
                    else:
                        report_step("Von YouTube laden")
                        self.events.put(("status", f"Lade Audio {index + 1} von {len(self.batch)} von YouTube"))
                        download_directory = tempfile.TemporaryDirectory()
                        downloaded = downloader.download(item, Path(download_directory.name))
                        source = resolver.resolve(self.link_output_directory / downloaded.name, "mp3")
                        shutil.move(downloaded, source)
                        if source.name != downloaded.name:
                            renamed.append(source.name)
                    archive.remember_audio(item, source)
                    output_source = source
                    self.events.put(("status", f"Verarbeite {index + 1} von {len(self.batch)}: {source.name}"))
                text_extension = "txt" if extension == "md" else extension
                if transcript:
                    if self.convert_audio.get():
                        skip_step("Audio umwandeln")
                    skip_step(f"Transkribieren, verwende {transcript.name}")
                    target = transcript
                else:
                    input_path = str(existing_wav or source)
                    if self.convert_audio.get() and existing_wav:
                        skip_step(f"Audio umwandeln, verwende {existing_wav.name}")
                    elif self.convert_audio.get():
                        report_step("Audio umwandeln")
                        handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                        temporary_wav = handle.name
                        handle.close()
                        self.runner.run([ffmpeg, "-y", "-i", str(source), "-ar", "16000", "-ac", "1", temporary_wav])
                        input_path = temporary_wav
                    target = resolver.resolve(output_source, text_extension)
                    report_step("Transkribieren")
                    self.runner.run([whisper, "-m", model, "-f", input_path, "-l", language, output_flag, *hint_arguments, "-of", str(target)[: -len(text_extension) - 1]])
                    if not target.exists():
                        raise OSError("whisper-cli hat keine Ausgabedatei erzeugt (siehe Terminal-Ausgabe)")
                    if not target.read_text(encoding="utf-8", errors="replace").strip():
                        self.runner.warn("Das Transkript ist leer.")
                    if isinstance(item, YouTubeLink) and text_extension == "txt":
                        archive.remember_transcript(item, target, language, model, hints)
                    if target.name != f"{source.stem}.{text_extension}":
                        renamed.append(target.name)
                self.events.put(("transcript", target))
                if formatter:
                    report_step("Markdown formatieren")
                    self.events.put(("status", f"Formatiere mit {self.language_model.get()}: {source.name}"))
                    formatter.client.load(self.language_model.get())
                    document = formatter.format(target.read_text(encoding="utf-8", errors="replace"), source.stem, language)
                    markdown = resolver.resolve(output_source, "md")
                    markdown.write_text(document, encoding="utf-8")
                    self.events.put(("transcript", markdown))
                    if markdown.name != f"{source.stem}.md":
                        renamed.append(markdown.name)
                self.events.put(("success", item))
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                details = getattr(error, "stderr", None) or ""
                reason = details.strip().splitlines()[-1] if details.strip() else str(error)
                self.runner.log(f"Fehler bei {source.name}: {reason}")
                self.events.put(("failure", (item, reason)))
            except Exception as error:
                self.runner.log(traceback.format_exc())
                self.events.put(("failure", (item, f"Unerwarteter Fehler: {error}")))
            finally:
                if temporary_wav:
                    Path(temporary_wav).unlink(missing_ok=True)
                if download_directory:
                    download_directory.cleanup()
        if formatter:
            formatter.client.unload()
        summary = f"{len(self.batch)} Datei(en) verarbeitet"
        if renamed:
            summary += f" (neuer Name, da bereits vorhanden: {', '.join(renamed)})"
        self.events.put(("done", summary))

    def _finish_run(self, summary: str) -> None:
        """Unlock the controls, keep the result visible and tell the user."""
        self.busy = False
        self.current = None
        self._render_files()
        result = self._summarize()
        self.status.set(result)
        failed = any(self.reports[item].state == FileReport.FAILED for item in self.batch)
        show = messagebox.showwarning if failed else messagebox.showinfo
        show("Fertig", f"{summary}.\n{result}\n\nDoppelklick auf eine Datei zeigt Details. Die Ausgabe liegt neben der Originaldatei, bei YouTube-Links im Ordner Downloads.", parent=self.root)

    def _poll_events(self) -> None:
        """Apply worker updates on the Tk main thread."""
        try:
            while True:
                event, value = self.events.get_nowait()
                if event == "log":
                    self.log_panel.append(str(value))
                elif event == "transcript":
                    self.last_transcript = value
                elif event == "status":
                    self.status.set(str(value))
                elif event == "begin":
                    self.current = value
                elif event == "step":
                    self.reports[self.current].start_step(*value)
                    self._render_table()
                elif event == "problem":
                    if self.busy and self.current in self.reports:
                        self.reports[self.current].add_problem(str(value))
                elif event == "success":
                    self.reports[value].succeed()
                    self._render_table()
                elif event == "failure":
                    item, reason = value
                    self.reports[item].fail(reason)
                    self._render_table()
                elif event == "done":
                    self._finish_run(str(value))
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)


def main() -> None:
    """Start the native desktop application."""
    root = TkinterDnD.Tk()
    TranscribApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
