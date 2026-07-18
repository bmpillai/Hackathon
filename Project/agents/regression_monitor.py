from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops


class RegressionMonitor:
    """Compare two screenshots and produce a visual difference report."""

    def compare(self, old_image_path: str | Path, new_image_path: str | Path, threshold: float = 0.01) -> dict[str, Any]:
        """Compare two images and return a structured report."""
        old_path = Path(old_image_path).resolve()
        new_path = Path(new_image_path).resolve()

        if not old_path.exists() or not new_path.exists():
            raise FileNotFoundError("Both image files must exist to compare them.")

        old_image = Image.open(old_path).convert("RGB")
        new_image = Image.open(new_path).convert("RGB")

        if old_image.size != new_image.size:
            raise ValueError("Images must have the same dimensions for comparison.")

        diff_image = ImageChops.difference(old_image, new_image)
        bbox = diff_image.getbbox()
        if bbox is None:
            diff_pixels = 0
        else:
            diff_pixels = sum(
                sum(1 for pixel in row if pixel != (0, 0, 0))
                for row in list(diff_image.crop(bbox).getdata())
            )

        total_pixels = old_image.width * old_image.height
        difference_percent = round((diff_pixels / total_pixels) * 100, 4) if total_pixels else 0.0
        passed = difference_percent <= threshold * 100

        output_path = self._write_comparison_image(old_image, new_image, diff_image, old_path, new_path)

        return {
            "difference_percent": difference_percent,
            "pass": passed,
            "status": "pass" if passed else "fail",
            "threshold_percent": round(threshold * 100, 4),
            "comparison_image": str(output_path),
        }

    def save_report(self, report: dict[str, Any], path: str | Path | None = None) -> Path:
        """Save the comparison report to disk."""
        target_path = Path(path) if path else Path("reports/regression_report.json")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return target_path

    def _write_comparison_image(
        self,
        old_image: Image.Image,
        new_image: Image.Image,
        diff_image: Image.Image,
        old_path: Path,
        new_path: Path,
    ) -> Path:
        output_path = old_path.parent / f"{old_path.stem}_vs_{new_path.stem}_comparison.png"
        comparison = Image.new("RGB", (old_image.width * 3, old_image.height))

        comparison.paste(old_image, (0, 0))
        comparison.paste(new_image, (old_image.width, 0))
        comparison.paste(diff_image, (old_image.width * 2, 0))
        comparison.save(output_path)
        return output_path
