"""Download the audio track of a YouTube video with yt-dlp."""

from __future__ import annotations

import os
from pathlib import Path

from command_runner import CommandRunner
from youtube_link import YouTubeLink


class YouTubeDownloader:
    """Run yt-dlp to fetch a video's audio as an MP3 file."""

    PATH_MARKER = "DOWNLOADED_FILE:"
    TITLE_MARKER = "EXPECTED_FILE:"
    FILE_TEMPLATE = "%(title).150B.%(ext)s"

    def __init__(self, executable: str, search_path: str, runner: CommandRunner) -> None:
        """Store the yt-dlp path and the PATH it needs to find ffmpeg and deno."""
        self.executable = executable
        self.search_path = search_path
        self.runner = runner

    def download(self, link: YouTubeLink, directory: Path) -> Path:
        """Save the audio into the directory and return the created file."""
        command = [
            self.executable, "--no-playlist", "--extract-audio", "--audio-format", "mp3",
            "--output", str(directory / self.FILE_TEMPLATE),
            "--no-quiet", "--progress", "--newline",
            "--print", f"after_move:{self.PATH_MARKER}%(filepath)s", "--", link.url,
        ]
        paths = self._run(command, self.PATH_MARKER)
        if not paths:
            raise OSError("yt-dlp hat keine Audiodatei erzeugt (läuft der Stream noch?)")
        return Path(paths[-1])

    def find_title(self, link: YouTubeLink) -> str:
        """Return the file name without extension that a download would get, without downloading."""
        command = [
            self.executable, "--no-playlist", "--skip-download", "--output", self.FILE_TEMPLATE,
            "--print", f"{self.TITLE_MARKER}%(filename)s", "--", link.url,
        ]
        names = self._run(command, self.TITLE_MARKER)
        if not names:
            raise OSError("yt-dlp konnte den Videotitel nicht lesen")
        return Path(names[-1]).stem

    def _run(self, command: list[str], marker: str) -> list[str]:
        """Run yt-dlp and return the output lines that start with the marker, without it."""
        output = self.runner.run(command, environment={**os.environ, "PATH": self.search_path, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
        return [line.removeprefix(marker) for line in output.splitlines() if line.startswith(marker)]
