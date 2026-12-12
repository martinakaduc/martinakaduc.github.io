#!/usr/bin/env python3
"""Extract the curated publication visuals without copying whole manuscript pages.

Install dependencies with: python3 -m pip install pymupdf pillow pyyaml
Run from any directory. Optional arguments restrict generation to bibliography keys.
The LIBKT source is in the sibling research checkout named in the manifest.
"""

from io import BytesIO
from pathlib import Path
import sys

import pymupdf
from PIL import Image, ImageOps
import yaml


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "assets/img/publication_preview"


def main():
    previews = yaml.safe_load((ROOT / "_data/publication_previews.yml").read_text())
    keys = sys.argv[1:] or list(previews)
    unknown = set(keys) - previews.keys()
    if unknown:
        raise SystemExit(f"Unknown publication keys: {', '.join(sorted(unknown))}")

    DESTINATION.mkdir(parents=True, exist_ok=True)
    for key in keys:
        preview = previews[key]
        with pymupdf.open(ROOT / preview["source_pdf"]) as document:
            page = document[preview["page"] - 1]
            crop = pymupdf.Rect(preview["crop"])
            if crop.is_empty or not page.rect.contains(crop):
                raise ValueError(f"Invalid crop for {key}: {crop}")
            # Keep fine labels sharp in the expanded image, including vector figures.
            scale = 1600 / max(crop.width, crop.height)
            pixels = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=crop, alpha=False)
            full = Image.open(BytesIO(pixels.tobytes("png"))).convert("RGB")
            full = ImageOps.expand(full, border=12, fill="white")
            full.save(DESTINATION / f"{key}.webp", quality=90, method=6)

            # A consistent canvas preserves the complete figure at thumbnail size.
            thumbnail = ImageOps.contain(full, (456, 336), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (480, 360), "white")
            canvas.paste(thumbnail, ((480 - thumbnail.width) // 2, (360 - thumbnail.height) // 2))
            canvas.save(DESTINATION / f"{key}-480.webp", quality=88, method=6)
            print(f"{key}: PDF page {preview['page']}, {preview['figure']}")


if __name__ == "__main__":
    main()
