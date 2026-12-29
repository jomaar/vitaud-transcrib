"""Talk to Claude models through the Anthropic API."""

from __future__ import annotations

import anthropic

from command_runner import CommandRunner


class ClaudeClient:
    """Send prompts to Claude; offers the same methods as LmStudioClient."""

    # Display name: (model id, US dollars per million input tokens, per million output tokens)
    MODELS = {
        "Claude Opus 5.6 (Cloud, kostenpflichtig)": ("claude-opus-5-6", 4.0, 20.0),
        "Claude Sonnet 5.6 (Cloud, kostenpflichtig)": ("claude-sonnet-5-6", 2.0, 10.0),
    }
    MAX_TOKENS = 16000

    def __init__(self, api_key: str, runner: CommandRunner) -> None:
        """Create the API connection and store the runner that logs messages."""
        self.runner = runner
        self.connection = anthropic.Anthropic(api_key=api_key)
        self.model = ""
        self.prices = (0.0, 0.0)
        self.cost = 0.0

    def load(self, model: str) -> None:
        """Select the model by its display name; nothing has to be loaded."""
        self.model, *prices = self.MODELS[model]
        self.prices = tuple(prices)

    def ask(self, prompt: str) -> str:
        """Return Claude's answer to a single prompt; raises OSError if the API fails."""
        try:
            message = self.connection.messages.create(
                model=self.model,
                max_tokens=self.MAX_TOKENS,
                output_config={"effort": "medium"},
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.AuthenticationError as error:
            raise OSError("Der Claude-API-Schlüssel wurde abgelehnt.") from error
        except anthropic.APIError as error:
            raise OSError(f"Claude-API: {error.message}") from error
        self._log_usage(message.usage)
        if message.stop_reason != "end_turn":
            self.runner.warn(f"Claude hat die Antwort vorzeitig beendet ({message.stop_reason}).")
        return "".join(block.text for block in message.content if block.type == "text").strip()

    def unload(self) -> None:
        """Log the estimated total cost of the run."""
        self.runner.log(f"Claude: geschätzte Kosten insgesamt ${self.cost:.2f}")

    def _log_usage(self, usage: anthropic.types.Usage) -> None:
        """Add the cost of one answer and log its token counts."""
        cost = (usage.input_tokens * self.prices[0] + usage.output_tokens * self.prices[1]) / 1_000_000
        self.cost += cost
        self.runner.log(f"Claude: {usage.input_tokens} Tokens gesendet, {usage.output_tokens} empfangen, ca. ${cost:.3f}")
