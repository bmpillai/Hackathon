from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright

from .models import ExecutionResult
from .utils import build_output_paths, validate_url


async def execute_url(
    url: str,
    output_dir: Optional[str | Path] = None,
    headless: bool = True,
) -> ExecutionResult:
    """Open a browser, navigate to a URL, capture a screenshot, record a video, and return the result."""
    started_at = time.perf_counter()

    try:
        normalized_url = validate_url(url)
        screenshot_path, video_path = build_output_paths(normalized_url, output_dir)

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=headless)
            context = None
            page = None
            try:
                context = await browser.new_context(
                    viewport={"width": 1440, "height": 900},
                    record_video_dir=str(video_path.parent),
                )
                page = await context.new_page()
                response = await page.goto(normalized_url, wait_until="domcontentloaded", timeout=30000)
                title = await page.title()
                await page.screenshot(path=str(screenshot_path), full_page=False)

                await context.close()
                context = None

                recorded_video_path: Optional[Path] = None
                if page.video is not None:
                    generated_video_path = await page.video.path()
                    if generated_video_path:
                        recorded_video_path = Path(generated_video_path)

                if recorded_video_path and recorded_video_path.exists() and recorded_video_path != video_path:
                    recorded_video_path.rename(video_path)

                duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
                return ExecutionResult(
                    success=True,
                    url=normalized_url,
                    title=title,
                    screenshot_path=str(screenshot_path),
                    video_path=str(video_path) if video_path.exists() else None,
                    status_code=response.status if response else None,
                    message="Browser execution completed successfully.",
                    duration_ms=duration_ms,
                )
            finally:
                if context is not None:
                    await context.close()
                if browser is not None:
                    await browser.close()
    except Exception as exc:  # pragma: no cover - defensive handling for runtime failures
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        return ExecutionResult(
            success=False,
            url=url,
            error=str(exc),
            message="Browser execution failed.",
            duration_ms=duration_ms,
        )
