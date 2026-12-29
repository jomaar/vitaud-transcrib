"""Find words that a language model lost, added or replaced in a transcript.

Command line: python transcript_comparer.py transcript.txt document.md
Exit code: 0 = no differences, 1 = differences found, 2 = files could not be read.
"""

from __future__ import annotations

import argparse
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

from text_finding import TextFinding


class TranscriptComparer:
    """Compare a transcript with its Markdown version word by word."""

    CONTEXT_WORDS = 4
    SEVERE_RUN = 8
    WORD = re.compile(r"\w+")
    UNCERTAIN_MARK = re.compile(r"\s*\[\?\]")
    GLOSSARY = re.compile(r"^## (?:Glossar|Glossary)\s*$", re.MULTILINE)
    NOT_SPOKEN = re.compile(r"^(?:#+ .*|- \[.*\]\(#.*\))$", re.MULTILINE)

    def compare_document(self, transcript: str, document: str) -> list[TextFinding]:
        """Compare a complete document, ignoring its glossary."""
        glossaries = list(self.GLOSSARY.finditer(document))
        return self.compare(transcript, document[: glossaries[-1].start()] if glossaries else document)

    def compare(self, transcript: str, markdown: str) -> list[TextFinding]:
        """Return all differences in wording, ignoring headings, contents and [?] marks."""
        markdown = self.UNCERTAIN_MARK.sub("", self.NOT_SPOKEN.sub("", markdown))
        old, old_questions = self._read_words(transcript)
        new, new_questions = self._read_words(markdown)
        old_keys = [word.casefold() for word in old]
        new_keys = [word.casefold() for word in new]
        findings = []
        for operation, start, end, new_start, new_end in SequenceMatcher(None, old_keys, new_keys, autojunk=False).get_opcodes():
            if operation == "equal":
                for offset in range(end - start):
                    if new_questions[new_start + offset] and not old_questions[start + offset]:
                        position = new_start + offset
                        findings.append(TextFinding(TextFinding.QUESTION, self._context(new, position), "", f"{new[position]}?"))
            elif "".join(old_keys[start:end]) != "".join(new_keys[new_start:new_end]):
                repeated = operation == "delete" and self._contains(new_keys, old_keys[start:end])
                findings.append(self._describe_change(old, new, (start, end), (new_start, new_end), repeated))
        return findings

    def _describe_change(self, old: list[str], new: list[str], old_range: tuple[int, int], new_range: tuple[int, int], repeated: bool) -> TextFinding:
        """Classify one changed passage; long losses and additions are severe."""
        original = old[slice(*old_range)]
        changed = new[slice(*new_range)]
        if repeated and len(original) > 1:
            kind = TextFinding.REPETITION
        elif not changed:
            kind = TextFinding.MISSING
        elif not original:
            kind = TextFinding.ADDED
        else:
            kind = TextFinding.REPLACED
        severe = kind != TextFinding.REPETITION and max(len(original), len(changed)) >= self.SEVERE_RUN
        return TextFinding(kind, self._context(old, old_range[0]), " ".join(original), " ".join(changed), severe)

    def _read_words(self, text: str) -> tuple[list[str], list[bool]]:
        """Return the words and, for each one, whether a question mark follows it."""
        matches = list(self.WORD.finditer(text))
        ends = [match.start() for match in matches[1:]] + [len(text)]
        return [match.group() for match in matches], ["?" in text[match.end() : end] for match, end in zip(matches, ends)]

    def _context(self, words: list[str], position: int) -> str:
        """Return the words just before a position, to make it easy to find."""
        return " ".join(words[max(0, position - self.CONTEXT_WORDS) : position])

    def _contains(self, words: list[str], passage: list[str]) -> bool:
        """Tell whether the passage still occurs somewhere in the words."""
        return f" {' '.join(passage)} " in f" {' '.join(words)} "


def main() -> int:
    """Compare the two files named on the command line and print the findings."""
    parser = argparse.ArgumentParser(description="Compare a transcript with its Markdown version.")
    parser.add_argument("transcript", type=Path, help="raw transcript (.txt)")
    parser.add_argument("markdown", type=Path, help="formatted document (.md)")
    arguments = parser.parse_args()
    try:
        transcript = arguments.transcript.read_text(encoding="utf-8")
        document = arguments.markdown.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Datei konnte nicht gelesen werden: {error}", file=sys.stderr)
        return 2
    findings = TranscriptComparer().compare_document(transcript, document)
    for finding in findings:
        print(("!! " if finding.severe else "   ") + finding.describe())
    print(f"{len(findings)} Abweichung(en), davon {sum(finding.severe for finding in findings)} schwer (!!)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
