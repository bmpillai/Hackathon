from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class AdaptiveRepairAgent:
    """Attempt safe, conservative repairs for generated Playwright scripts.

    This agent does not execute the browser. It only edits the script text based on
    high-confidence, explicit failure patterns such as missing wait conditions,
    timeout issues, and obvious retry needs.
    """

    def repair(self, script_text: str, diagnosis_report: dict[str, Any]) -> dict[str, Any]:
        """Return an updated script and a repair report."""
        confidence = float(diagnosis_report.get("confidence", 0.0))
        summary = str(diagnosis_report.get("summary", "")).lower()
        root_causes = diagnosis_report.get("root_causes", [])

        if confidence < 0.75:
            return {
                "updated_script": script_text,
                "repair_report": {
                    "status": "cannot_safely_repair",
                    "reason": "Confidence is too low to make a safe repair.",
                    "confidence": confidence,
                },
            }

        updated_script = script_text
        changes: list[str] = []

        if "timeout" in summary or any("ready" in item.lower() for item in root_causes):
            updated_script = self._inject_waits(updated_script)
            changes.append("Added explicit wait logic before interaction steps.")

        if any("selector" in item.lower() or "locator" in item.lower() for item in root_causes):
            updated_script = self._inject_retry_logic(updated_script)
            changes.append("Added retry logic around interaction steps.")

        if not changes:
            return {
                "updated_script": script_text,
                "repair_report": {
                    "status": "no_safe_changes",
                    "reason": "No safe repair pattern matched the diagnosis report.",
                    "confidence": confidence,
                },
            }

        return {
            "updated_script": updated_script,
            "repair_report": {
                "status": "repaired",
                "confidence": confidence,
                "changes": changes,
                "summary": summary,
            },
        }

    def save_script(self, script_text: str, path: str | Path | None = None) -> Path:
        """Save the updated script to disk."""
        target_path = Path(path) if path else Path("reports/updated_script.py")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(script_text, encoding="utf-8")
        return target_path

    def save_report(self, report: dict[str, Any], path: str | Path | None = None) -> Path:
        """Save the repair report to disk."""
        target_path = Path(path) if path else Path("reports/repair_report.json")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return target_path

    def _inject_waits(self, script_text: str) -> str:
        if "wait_for_timeout" in script_text:
            return script_text

        marker = "            await page.goto(url, wait_until=\"domcontentloaded\")\n"
        replacement = (
            marker
            + "\n"
            + "            await page.wait_for_load_state(\"networkidle\")\n"
            + "            await page.wait_for_timeout(1000)\n"
        )
        return script_text.replace(marker, replacement, 1)

    def _inject_retry_logic(self, script_text: str) -> str:
        if "for attempt in range" in script_text:
            return script_text

        marker = "            # TODO: Add the specific steps for the flow: Login\n"
        replacement = (
            marker
            + "            for attempt in range(3):\n"
            + "                try:\n"
            + "                    # TODO: Add the specific steps for the flow: Login\n"
            + "                    break\n"
            + "                except Exception:\n"
            + "                    if attempt == 2:\n"
            + "                        raise\n"
        )
        return script_text.replace(marker, replacement, 1)
