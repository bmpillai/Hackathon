from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ScriptGeneratorAgent:
    """Generate a readable Python Playwright script for a named user flow.

    This agent only generates code. It does not execute the script, repair it,
    or analyze failures.
    """

    def generate_script(self, flow: str) -> str:
        """Return a Playwright script as a string for the given flow."""
        flow_name = flow.strip().title()
        return self._build_script(flow_name)

    def save_script(self, code: str, path: str | Path | None = None) -> Path:
        """Save the generated script to disk."""
        target_path = Path(path) if path else Path("reports/generated_script.py")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(code, encoding="utf-8")
        return target_path

    def _build_script(self, flow_name: str) -> str:
        return f'''import asyncio
from playwright.async_api import async_playwright


async def main() -> None:
    """Generated Playwright script for the flow: {flow_name}."""
    async with async_playwright() as p:
        # Launch a headless browser for the automation flow.
        browser = await p.chromium.launch(headless=True)

        # Create a new browser context with a standard viewport.
        context = await browser.new_context(viewport={{"width": 1440, "height": 900}})
        page = await context.new_page()

        try:
            # Replace this URL with the target page for the flow.
            flow_name = "{flow_name}"
            url = "https://example.com"
            await page.goto(url, wait_until="domcontentloaded")

            # TODO: Add the specific steps for the flow: {flow_name}
            # Example actions:
            # await page.get_by_label("Email").fill("user@example.com")
            # await page.get_by_role("button", name="Log in").click()

            print(f"Completed flow: {flow_name}")
        finally:
            await context.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
'''
