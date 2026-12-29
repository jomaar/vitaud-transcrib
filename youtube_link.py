"""Represent a YouTube video waiting in the transcription queue."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class YouTubeLink:
    """A single YouTube video, identified by its video ID."""

    video_id: str

    PATTERN = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^\s#]*?&)?v=|shorts/|live/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})")

    @property
    def url(self) -> str:
        """Return the canonical watch address of the video."""
        return f"https://www.youtube.com/watch?v={self.video_id}"

    @property
    def name(self) -> str:
        """Return the label shown in the queue and in messages."""
        return f"youtube.com/watch?v={self.video_id}"

    @classmethod
    def find_all(cls, text: str) -> list[YouTubeLink]:
        """Return every distinct video linked in a piece of text."""
        return [cls(video_id) for video_id in dict.fromkeys(cls.PATTERN.findall(text))]
