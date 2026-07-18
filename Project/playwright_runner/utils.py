from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse


def ensure_directory(path: Path) -> Path:
    """Create a directory if it does not already exist."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_output_directories(base_dir: Optional[str | Path] = None) -> Tuple[Path, Path]:
    """Resolve screenshot and video output directories for execution artifacts."""
    project_root = Path(__file__).resolve().parent.parent
    base_path = Path(base_dir).expanduser() if base_dir else project_root
    screenshots_dir = ensure_directory(base_path / "screenshots")
    videos_dir = ensure_directory(base_path / "videos")
    return screenshots_dir, videos_dir


def build_output_paths(url: str, base_dir: Optional[str | Path] = None) -> Tuple[Path, Path]:
    """Create deterministic file paths for an execution artifact set."""
    screenshots_dir, videos_dir = resolve_output_directories(base_dir)
    parsed_url = urlparse(url)
    host_slug = re.sub(r"[^a-zA-Z0-9]+", "-", parsed_url.netloc or "site").strip("-")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    screenshot_path = screenshots_dir / f"{host_slug}_{timestamp}.png"
    video_path = videos_dir / f"{host_slug}_{timestamp}.webm"
    return screenshot_path, video_path


def validate_url(url: str) -> str:
    """Validate that the supplied URL uses an HTTP or HTTPS scheme."""
    parsed_url = urlparse(url)
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise ValueError("URL must be a valid http or https address.")
    return url
