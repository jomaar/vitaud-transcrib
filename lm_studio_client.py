"""Talk to local language models through LM Studio's lms command."""

from __future__ import annotations

import json
import re
import subprocess

from command_runner import CommandRunner


class LmStudioClient:
    """Load a model, send prompts to it and unload it again."""

    IDENTIFIER = "vitaud-transcrib"
    CONTEXT_LENGTH = 32768
    CONTROL_CODES = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\r")

    def __init__(self, executable: str, runner: CommandRunner) -> None:
        """Store the path of the lms command and the runner that logs its output."""
        self.executable = executable
        self.runner = runner
        self.identifier: str | None = None
        self.loaded_here = False

    def list_models(self) -> list[str]:
        """Return the keys of all downloaded language models."""
        return [model["modelKey"] for model in json.loads(self._run("ls", "--llm", "--json", show_output=False))]

    def load(self, model: str) -> None:
        """Make the model available, reusing an instance that is already loaded."""
        if self.identifier:
            return
        for instance in json.loads(self._run("ps", "--json", show_output=False)):
            if instance.get("modelKey") == model:
                self.identifier = instance["identifier"]
                return
        self._run("load", model, "--context-length", str(self.CONTEXT_LENGTH), "--identifier", self.IDENTIFIER, "--ttl", "900", "--yes")
        self.identifier = self.IDENTIFIER
        self.loaded_here = True

    def ask(self, prompt: str) -> str:
        """Return the model's answer to a single prompt."""
        arguments = ("chat", self.identifier, "--prompt", prompt, "--yes", "--dont-fetch-catalog")
        try:
            answer = self._run(*arguments, "--reasoning", "off", report_problems=False)
        except subprocess.CalledProcessError:
            answer = self._run(*arguments)
        answer = re.sub(r"<think>.*?</think>", "", self.CONTROL_CODES.sub("", answer), flags=re.DOTALL).strip()
        return re.sub(r"\A```(?:markdown)?\n|\n```\Z", "", answer).strip()

    def unload(self) -> None:
        """Free the memory, but only if this client loaded the model."""
        if self.loaded_here:
            try:
                self._run("unload", self.IDENTIFIER)
            except (OSError, subprocess.SubprocessError) as error:
                self.runner.warn(f"Modell konnte nicht entladen werden: {error}")
        self.identifier = None
        self.loaded_here = False

    def _run(self, *arguments: str, show_output: bool = True, report_problems: bool = True) -> str:
        """Run one lms command and return its standard output."""
        return self.runner.run([self.executable, *arguments], timeout=900, show_output=show_output, report_problems=report_problems)
