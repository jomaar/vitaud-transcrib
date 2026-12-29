"""Remember which local files belong to which YouTube video."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from youtube_link import YouTubeLink


class YouTubeArchive:
    """Find earlier downloads and transcripts so that they can be reused."""

    INDEX_PATH = Path.home() / "Library" / "Application Support" / "Vitaud Transcrib" / "youtube_archive.json"

    def __init__(self, directory: Path, log: Callable[[str], None], index_path: Path = INDEX_PATH) -> None:
        """Store the download folder and load the index of known videos."""
        self.directory = directory
        self.log = log
        self.index_path = index_path
        self.entries = self._load()

    def find_audio_path(self, link: YouTubeLink, find_title: Callable[[], str]) -> Path | None:
        """Return the video's MP3 path if any of its files exist; the MP3 itself may be gone."""
        entry = self.entries.get(link.video_id)
        if entry and self._has_files(link, Path(entry["audio"])):
            return Path(entry["audio"])
        audio = self.directory / f"{find_title()}.mp3"
        owners = {video_id for video_id, known in self.entries.items() if known["audio"] == str(audio)}
        if owners - {link.video_id} or not self._has_files(link, audio):
            return None
        self.log(f"Vorhandene Dateien anhand des Videotitels gefunden: {audio.stem}")
        return audio

    def find_wav(self, audio: Path) -> Path | None:
        """Return the WAV file next to the MP3 path if it is usable."""
        wav = audio.with_name(f"{audio.stem}.wav")
        return wav if self.has_content(wav) else None

    def find_transcript(self, link: YouTubeLink, audio: Path, language: str, model: str, hints: str) -> Path | None:
        """Return the newest text transcript made with matching settings, or an older one with unknown settings."""
        recorded = self.entries.get(link.video_id, {}).get("transcripts", [])
        for transcript in reversed(recorded):
            same_settings = transcript["language"] == language and transcript["model"] == model and hints in ("", transcript["hints"])
            if same_settings and self._has_text(Path(transcript["path"])):
                return Path(transcript["path"])
        unrecorded = self._default_transcript(audio)
        if str(unrecorded) in {transcript["path"] for transcript in recorded} or not self._has_text(unrecorded):
            return None
        self.log("Sprache und Whisper-Modell dieses älteren Transkripts sind unbekannt. Zum Neuerstellen die TXT-Datei löschen.")
        return unrecorded

    def remember_audio(self, link: YouTubeLink, audio: Path) -> None:
        """Record where the video's MP3 file is stored."""
        self.entries.setdefault(link.video_id, {"transcripts": []})["audio"] = str(audio)
        self._save()

    def remember_transcript(self, link: YouTubeLink, path: Path, language: str, model: str, hints: str) -> None:
        """Record a text transcript of a remembered video and the settings that produced it."""
        entry = self.entries[link.video_id]
        entry["transcripts"] = [known for known in entry["transcripts"] if known["path"] != str(path)]
        entry["transcripts"].append({"path": str(path), "language": language, "model": model, "hints": hints})
        self._save()

    @staticmethod
    def has_content(path: Path) -> bool:
        """Return whether the path is a file that is not empty."""
        return path.is_file() and path.stat().st_size > 0

    def _has_files(self, link: YouTubeLink, audio: Path) -> bool:
        """Return whether an MP3, WAV or text transcript exists for the video."""
        recorded = self.entries.get(link.video_id, {}).get("transcripts", [])
        transcripts = [self._default_transcript(audio), *(Path(known["path"]) for known in recorded)]
        return self.has_content(audio) or self.find_wav(audio) is not None or any(self._has_text(path) for path in transcripts)

    @staticmethod
    def _default_transcript(audio: Path) -> Path:
        """Return the unnumbered transcript path next to the MP3 path."""
        return audio.with_name(f"{audio.stem}.txt")

    @staticmethod
    def _has_text(path: Path) -> bool:
        """Return whether the path is a text file with more than whitespace."""
        return path.is_file() and bool(path.read_text(encoding="utf-8", errors="replace").strip())

    def _load(self) -> dict[str, dict]:
        """Read the index, starting empty if it is missing or damaged."""
        try:
            entries = json.loads(self.index_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as error:
            self.log(f"YouTube-Archiv konnte nicht gelesen werden: {error}")
            return {}
        return entries if isinstance(entries, dict) else {}

    def _save(self) -> None:
        """Replace the index atomically; a failure only costs later reuse."""
        try:
            self.index_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.index_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(self.index_path)
        except OSError as error:
            self.log(f"YouTube-Archiv konnte nicht gespeichert werden: {error}")
