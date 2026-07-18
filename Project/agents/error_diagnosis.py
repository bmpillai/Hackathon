from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ErrorDiagnosisAgent:
    """Provide a structured diagnosis for a Playwright failure.

    This agent does not modify scripts, execute the browser, or repair selectors.
    It only analyzes the supplied exception, logs, and screenshot path.
    """

    def diagnose(self, exception: str, logs: str | None = None, screenshot_path: str | None = None) -> dict[str, Any]:
        """Return a structured JSON-compatible diagnosis payload."""
        normalized_logs = (logs or "").strip()
        normalized_exception = (exception or "").strip()
        screenshot = screenshot_path or ""

        reason = self._infer_reason(normalized_exception, normalized_logs)
        root_causes = self._infer_root_causes(normalized_exception, normalized_logs)
        suggested_fixes = self._infer_fixes(normalized_exception, normalized_logs)

        return {
            "summary": reason,
            "root_causes": root_causes,
            "confidence": self._confidence(normalized_exception, normalized_logs),
            "suggested_fixes": suggested_fixes,
            "evidence": {
                "exception": normalized_exception,
                "logs": normalized_logs,
                "screenshot_path": screenshot,
            },
        }

    def save_json(self, payload: dict[str, Any], path: str | Path | None = None) -> Path:
        """Save the diagnosis report to disk."""
        target_path = Path(path) if path else Path("reports/error_diagnosis.json")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target_path

    def _infer_reason(self, exception: str, logs: str) -> str:
        if "timeout" in exception.lower() or "timed out" in logs.lower():
            return "The page or element did not become ready in time, so the automation stalled before completing the flow."
        if "no such element" in exception.lower() or "not found" in exception.lower():
            return "The script attempted to interact with an element that was not present or not yet available."
        if "net::err" in exception.lower() or "failed to load" in logs.lower():
            return "The page failed to load properly, likely due to a network or navigation problem."
        return "The script encountered an execution error that likely came from an unexpected page state or missing interaction target."

    def _infer_root_causes(self, exception: str, logs: str) -> list[str]:
        causes: list[str] = []
        if "timeout" in exception.lower() or "timed out" in logs.lower():
            causes.append("Element or page did not become ready within the expected time window.")
        if "no such element" in exception.lower() or "not found" in exception.lower():
            causes.append("The locator or selector targeted an element that was not available on the page.")
        if "net::err" in exception.lower() or "failed to load" in logs.lower():
            causes.append("Navigation or network conditions prevented the target page from loading correctly.")
        if not causes:
            causes.append("The failure likely came from an unexpected application state or an unhandled interaction condition.")
        return causes

    def _infer_fixes(self, exception: str, logs: str) -> list[str]:
        fixes: list[str] = []
        if "timeout" in exception.lower() or "timed out" in logs.lower():
            fixes.append("Add a longer wait or wait for a more specific page state before continuing.")
        if "no such element" in exception.lower() or "not found" in exception.lower():
            fixes.append("Verify the selector or locator and ensure the target element exists before interaction.")
        if "net::err" in exception.lower() or "failed to load" in logs.lower():
            fixes.append("Check network connectivity and confirm the page URL and route are valid.")
        if not fixes:
            fixes.append("Review the script steps and the page state around the failure point.")
        return fixes

    def _confidence(self, exception: str, logs: str) -> float:
        score = 0.4
        if exception:
            score += 0.2
        if logs:
            score += 0.2
        if "timeout" in exception.lower() or "timed out" in logs.lower():
            score += 0.1
        if "no such element" in exception.lower() or "not found" in exception.lower():
            score += 0.1
        return round(min(score, 0.99), 2)
