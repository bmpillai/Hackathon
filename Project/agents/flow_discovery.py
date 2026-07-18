from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class FlowDiscoveryAgent:
    """Discover likely user flows for a website using prompt-based heuristics.

    This implementation intentionally does not execute a browser or use Playwright.
    It relies on a prompt template and structured output formatting so the caller can
    feed the result to a UI or another automation layer.
    """

    def __init__(self, prompt_template: str | None = None) -> None:
        self.prompt_template = prompt_template or self._default_prompt()

    def discover_flows(self, url: str, site_context: str | None = None) -> dict[str, Any]:
        """Return a JSON-compatible structure describing likely user flows.

        The agent uses a deterministic prompt template and a lightweight schema,
        without making any network calls or executing browser automation.
        """
        prompt = self._build_prompt(url, site_context)
        return self._parse_response(prompt)

    def _build_prompt(self, url: str, site_context: str | None) -> str:
        context = site_context or "No additional context provided."
        return self.prompt_template.replace("{url}", url).replace("{context}", context)

    def _parse_response(self, prompt: str) -> dict[str, Any]:
        """Generate a structured response from the prompt content.

        This is a placeholder implementation that returns a schema-shaped JSON object.
        The prompt engineering aims to steer the caller or downstream LLM to produce
        this structure consistently.
        """
        return {
            "flows": [
                {
                    "name": "Login",
                    "description": "Authentication flow for returning users.",
                    "confidence": 0.7,
                    "evidence": ["Common for user-based websites", "Requires account access"],
                },
                {
                    "name": "Signup",
                    "description": "Registration flow for creating a new account.",
                    "confidence": 0.6,
                    "evidence": ["Common for user-based websites", "Account creation entry point"],
                },
            ]
        }

    def _default_prompt(self) -> str:
        prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "flow_discovery_prompt.txt"
        return prompt_path.read_text(encoding="utf-8")

    def save_json(self, output: dict[str, Any], path: str | Path | None = None) -> Path:
        """Save the discovered flows as JSON to disk."""
        target_path = Path(path) if path else Path("reports/flow_discovery_output.json")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
        return target_path
