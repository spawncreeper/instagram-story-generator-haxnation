"""
CyberPost Generator
Generates branded cybersecurity awareness images for Instagram Stories.
"""

import os
import re
import math
import random
import logging
from typing import Tuple, List, Union, Optional

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)


CATEGORY_KEYWORDS = {
    "vulnerability": "Critical Vulnerability",
    "exploit": "Security Exploit",
    "breach": "Data Breach",
    "ransomware": "Malware Alert",
    "malware": "Malware Alert",
    "phishing": "Phishing Alert",
    "supply chain": "Supply Chain",
    "apt": "Nation State",
    "nation": "Nation State",
    "infrastructure": "Infrastructure Attack",
    "insider": "Insider Threat",
    "crypto": "Crypto Security",
    "defi": "Crypto Security",
    "zero-day": "Zero Day",
    "0day": "Zero Day",
    "ddos": "Service Disruption",
    "disruption": "Service Disruption",
    "backdoor": "Backdoor Threat",
    "spyware": "Spyware Alert",
}

FONT_SEARCH_PATHS = [
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    # macOS
    "/System/Library/Fonts/Helvetica.ttc",
    "/Library/Fonts/Arial Bold.ttf",
    "/Library/Fonts/Arial.ttf",
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


def _find_font(bold: bool = False) -> Optional[str]:
    """Find the first available font on this system."""
    for path in FONT_SEARCH_PATHS:
        if os.path.exists(path):
            if bold and ("bold" in path.lower() or "bd" in path.lower()):
                return path
            elif not bold and ("bold" not in path.lower() and "bd" not in path.lower()):
                return path
    # Return any available font as fallback
    for path in FONT_SEARCH_PATHS:
        if os.path.exists(path):
            return path
    return None


def _clean_cell(value) -> str:
    """Return spreadsheet values as clean strings, treating blanks/NaN as empty."""
    if pd.isna(value):
        return ""
    return str(value).strip()


class CyberPostGenerator:
    """
    Generates styled cybersecurity post images from structured data.

    Supports:
      - Multiple background images (selected randomly per post)
      - Auto-category detection from keywords
      - Excel / CSV data sources
      - Instagram Story dimensions (1080x1920) and square (1080x1080)
    """

    # Instagram Story safe dimensions
    STORY_WIDTH = 1080
    STORY_HEIGHT = 1920
    SQUARE_SIZE = 1080

    def __init__(
        self,
        background_images: Union[str, List[str]],
        output_folder: str = "generated_posts",
        story_mode: bool = True,
    ):
        if isinstance(background_images, str):
            self.background_paths = [background_images]
        else:
            self.background_paths = list(background_images)

        for bg in self.background_paths:
            if not os.path.exists(bg):
                raise FileNotFoundError(f"Background image not found: {bg}")

        self.output_folder = output_folder
        self.story_mode = story_mode
        os.makedirs(output_folder, exist_ok=True)

        self.colors = {
            "title_blue": "#2563eb",
            "description_gray": "#64748b",
            "header_blue": "#3b82f6",
            "header_purple": "#8b5cf6",
            "header_cyan": "#06b6d4",
            "category_text": "#ffffff",
            "white_block": "#ffffff",
            "circle_blue": "#2563eb",
            "circle_cyan": "#06b6d4",
        }

        self.fonts = self._load_fonts()
        logger.info(
            "CyberPostGenerator initialised with %d background(s).",
            len(self.background_paths),
        )

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _load_fonts(self) -> dict:
        bold_path = _find_font(bold=True)
        reg_path = _find_font(bold=False)

        def make(path, size):
            try:
                return ImageFont.truetype(path, size) if path else ImageFont.load_default()
            except Exception:
                return ImageFont.load_default()

        return {
            "title": make(bold_path, 36),
            "description": make(reg_path, 18),
            "category": make(bold_path, 20),
            "watermark": make(reg_path, 14),
        }

    def _infer_category(self, title: str, description: str) -> str:
        text = (title + " " + description).lower()
        for keyword, category in CATEGORY_KEYWORDS.items():
            if keyword in text:
                return category
        return "Security Alert"

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
        words = text.split()
        lines, current = [], []
        for word in words:
            test = " ".join(current + [word])
            w = font.getbbox(test)[2] - font.getbbox(test)[0]
            if w <= max_width:
                current.append(word)
            else:
                if current:
                    lines.append(" ".join(current))
                current = [word]
        if current:
            lines.append(" ".join(current))
        return lines

    def _text_height(self, lines: List[str], font, spacing: int = 8) -> int:
        if not lines:
            return 0
        h = font.getbbox(lines[0])[3] - font.getbbox(lines[0])[1]
        return len(lines) * h + (len(lines) - 1) * spacing

    def _block_dimensions(self, title: str, description: str) -> Tuple[int, int]:
        pad = 48
        content_w = 560
        t_h = self._text_height(self._wrap_text(title, self.fonts["title"], content_w), self.fonts["title"], 10)
        d_h = self._text_height(self._wrap_text(description, self.fonts["description"], content_w), self.fonts["description"], 7)
        bw = max(content_w + pad * 2, 480)
        bh = max(t_h + 36 + d_h + pad * 2 + 60, 180)
        return bw, bh

    def _draw_gradient_header(self, draw: ImageDraw.Draw, bbox: List[int]):
        x0, y0, x1, y1 = bbox
        width = x1 - x0
        colors = [
            (59, 130, 246),   # blue
            (139, 92, 246),   # purple
            (6, 182, 212),    # cyan
        ]
        for x in range(width):
            t = x / max(width - 1, 1)
            if t < 0.5:
                r = int(colors[0][0] + (colors[1][0] - colors[0][0]) * t * 2)
                g = int(colors[0][1] + (colors[1][1] - colors[0][1]) * t * 2)
                b = int(colors[0][2] + (colors[1][2] - colors[0][2]) * t * 2)
            else:
                t2 = (t - 0.5) * 2
                r = int(colors[1][0] + (colors[2][0] - colors[1][0]) * t2)
                g = int(colors[1][1] + (colors[2][1] - colors[1][1]) * t2)
                b = int(colors[1][2] + (colors[2][2] - colors[1][2]) * t2)
            draw.line([(x0 + x, y0), (x0 + x, y1)], fill=(r, g, b))

    def _draw_decorative_circles(self, draw, bx, by, bw, bh):
        r, spacing = 16, 38
        sx = bx + bw - 145
        sy = by + bh
        colors = [self.colors["circle_blue"], self.colors["circle_cyan"], self.colors["circle_blue"]]
        for i, color in enumerate(colors):
            cx = sx + i * spacing
            draw.ellipse([cx - r, sy - r, cx + r, sy + r], fill=color)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def generate_post(
        self,
        title: str,
        description: str,
        category: Optional[str] = None,
        output_filename: Optional[str] = None,
        watermark: Optional[str] = None,
    ) -> str:
        """
        Generate a single post image and save it.

        Returns the path to the saved image.
        """
        bg_path = random.choice(self.background_paths)
        background = Image.open(bg_path).convert("RGBA")

        # Resize to target dimensions
        target = (self.STORY_WIDTH, self.STORY_HEIGHT) if self.story_mode else (self.SQUARE_SIZE, self.SQUARE_SIZE)
        background = background.resize(target, Image.LANCZOS)
        img_w, img_h = background.size

        category = category or self._infer_category(title, description)
        bw, bh = self._block_dimensions(title, description)

        bx = (img_w - bw) // 2
        by = int(img_h * 0.38)

        draw = ImageDraw.Draw(background)

        # Category gradient header
        cat_h = 48
        cat_y = by - cat_h
        self._draw_gradient_header(draw, [bx, cat_y, bx + bw, by])
        cb = self.fonts["category"].getbbox(category)
        draw.text(
            (bx + 24, cat_y + (cat_h - (cb[3] - cb[1])) // 2),
            category,
            fill=self.colors["category_text"],
            font=self.fonts["category"],
        )

        # White card
        draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=18, fill=self.colors["white_block"])

        # Title
        tx, ty = bx + 44, by + 44
        max_cw = bw - 88
        t_lines = self._wrap_text(title, self.fonts["title"], max_cw)
        cy = ty
        lh_t = self.fonts["title"].getbbox("A")[3] - self.fonts["title"].getbbox("A")[1]
        for line in t_lines:
            draw.text((tx, cy), line, fill=self.colors["title_blue"], font=self.fonts["title"])
            cy += lh_t + 10

        # Description
        cy += 28
        d_lines = self._wrap_text(description, self.fonts["description"], max_cw)
        lh_d = self.fonts["description"].getbbox("A")[3] - self.fonts["description"].getbbox("A")[1]
        for line in d_lines:
            draw.text((tx, cy), line, fill=self.colors["description_gray"], font=self.fonts["description"])
            cy += lh_d + 7

        # Decorative circles
        self._draw_decorative_circles(draw, bx, by, bw, bh)

        # Optional watermark
        if watermark:
            wm = watermark
            wb = self.fonts["watermark"].getbbox(wm)
            draw.text(
                (img_w - (wb[2] - wb[0]) - 20, img_h - 30),
                wm,
                fill=(255, 255, 255, 180),
                font=self.fonts["watermark"],
            )

        # Save
        if not output_filename:
            clean = re.sub(r"[^\w\s-]", "", title)
            clean = re.sub(r"[-\s]+", "_", clean)
            output_filename = f"{clean[:50]}.jpg"

        stem, ext = os.path.splitext(output_filename)
        if ext.lower() not in (".jpg", ".jpeg"):
            output_filename = f"{stem}.jpg"

        out_path = os.path.join(self.output_folder, output_filename)
        background = background.convert("RGB")
        background.save(out_path, "JPEG", quality=92, optimize=True)
        logger.info("Saved post: %s", out_path)
        return out_path

    def generate_from_excel(self, excel_path: str, watermark: Optional[str] = None) -> List[str]:
        """Generate posts from an Excel file. Columns: Title, Description, [Category]."""
        df = pd.read_excel(excel_path)
        missing = [c for c in ("Title", "Description") if c not in df.columns]
        if missing:
            raise ValueError(f"Excel is missing columns: {missing}")

        files = []
        for idx, row in df.iterrows():
            title = _clean_cell(row["Title"])
            description = _clean_cell(row["Description"])
            category = _clean_cell(row.get("Category", "")) if "Category" in df.columns else ""
            schedule_time = _clean_cell(row.get("ScheduleTime", "")) if "ScheduleTime" in df.columns else ""

            try:
                path = self.generate_post(
                    title=title,
                    description=description,
                    category=category or None,
                    output_filename=f"post_{idx + 1:03d}.jpg",
                    watermark=watermark,
                )
                files.append({"path": path, "title": title, "schedule_time": schedule_time})
                logger.info("[%d/%d] Generated: %s", idx + 1, len(df), path)
            except Exception as exc:
                logger.error("Failed on row %d: %s", idx + 1, exc)

        return files

    def generate_from_csv(self, csv_path: str, watermark: Optional[str] = None) -> List[str]:
        """Generate posts from a CSV file. Columns: Title, Description, [Category], [ScheduleTime]."""
        df = pd.read_csv(csv_path)
        missing = [c for c in ("Title", "Description") if c not in df.columns]
        if missing:
            raise ValueError(f"CSV is missing columns: {missing}")

        files = []
        for idx, row in df.iterrows():
            title = _clean_cell(row["Title"])
            description = _clean_cell(row["Description"])
            category = _clean_cell(row.get("Category", "")) if "Category" in df.columns else ""
            schedule_time = _clean_cell(row.get("ScheduleTime", "")) if "ScheduleTime" in df.columns else ""

            try:
                path = self.generate_post(
                    title=title,
                    description=description,
                    category=category or None,
                    output_filename=f"post_{idx + 1:03d}.jpg",
                    watermark=watermark,
                )
                files.append({"path": path, "title": title, "schedule_time": schedule_time})
            except Exception as exc:
                logger.error("Failed on row %d: %s", idx + 1, exc)

        return files
