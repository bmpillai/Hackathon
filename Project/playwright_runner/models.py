from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ExecutionResult:
    """Structured output returned after a browser execution completes."""

    success: bool
    url: str
    title: Optional[str] = None
    screenshot_path: Optional[str] = None
    video_path: Optional[str] = None
    status_code: Optional[int] = None
    error: Optional[str] = None
    message: str = ""
    duration_ms: Optional[float] = None

    def to_dict(self) -> dict[str, object]:
        return {
            "success": self.success,
            "url": self.url,
            "title": self.title,
            "screenshot_path": self.screenshot_path,
            "video_path": self.video_path,
            "status_code": self.status_code,
            "error": self.error,
            "message": self.message,
            "duration_ms": self.duration_ms,
        }
