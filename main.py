#!/usr/bin/env python3
"""
CyberPost Pipeline
End-to-end: Generate images → (optionally) publish/schedule to Instagram.

Usage examples
--------------
# Generate only
python main.py --data data/posts.xlsx --backgrounds backgrounds/

# Generate and post immediately
python main.py --data data/posts.xlsx --backgrounds backgrounds/ --post

# Generate and schedule (times must be in ScheduleTime column)
python main.py --data data/posts.xlsx --backgrounds backgrounds/ --post --schedule

# Dry run (no Instagram API calls)
python main.py --data data/posts.xlsx --backgrounds backgrounds/ --post --dry-run
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()  # Load .env before anything else

from generator import CyberPostGenerator
from scheduler import InstagramScheduler

# ------------------------------------------------------------------ #
# Logging setup
# ------------------------------------------------------------------ #
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("pipeline")


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def collect_backgrounds(folder_or_files: str) -> list[str]:
    p = Path(folder_or_files)
    if p.is_dir():
        imgs = [str(f) for f in p.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        if not imgs:
            raise FileNotFoundError(f"No images found in backgrounds folder: {p}")
        return sorted(imgs)
    return [folder_or_files]


def print_banner():
    print("""
╔══════════════════════════════════════════════════════╗
║        🔒  CyberPost Instagram Pipeline  🔒          ║
╚══════════════════════════════════════════════════════╝
""")


# ------------------------------------------------------------------ #
# Main pipeline
# ------------------------------------------------------------------ #

def run(args):
    print_banner()

    # 1. Collect background images
    logger.info("Loading backgrounds from: %s", args.backgrounds)
    backgrounds = collect_backgrounds(args.backgrounds)
    logger.info("Found %d background image(s).", len(backgrounds))

    # 2. Generate posts
    generator = CyberPostGenerator(
        background_images=backgrounds,
        output_folder=args.output,
        story_mode=not args.feed,
    )

    ext = Path(args.data).suffix.lower()
    watermark = args.watermark or os.getenv("WATERMARK_TEXT", "")

    if ext in (".xlsx", ".xls"):
        posts = generator.generate_from_excel(args.data, watermark=watermark or None)
    elif ext == ".csv":
        posts = generator.generate_from_csv(args.data, watermark=watermark or None)
    else:
        logger.error("Unsupported data file format: %s (use .xlsx or .csv)", ext)
        sys.exit(1)

    logger.info("✅ Generated %d post image(s) in '%s'.", len(posts), args.output)
    for p in posts:
        logger.info("   • %s", p["path"])

    if not args.schedule:
        for p in posts:
            p["schedule_time"] = ""

    # 3. Optionally post to Instagram
    if not args.post:
        logger.info("Skipping Instagram posting (pass --post to enable).")
        return

    if args.dry_run:
        logger.info("🔍 Dry run enabled — skipping actual API calls.")
        for p in posts:
            logger.info("   [dry-run] Would post: %s (scheduled: %s)", p["path"], p.get("schedule_time") or "immediately")
        return

    image_host_url = os.getenv("IMAGE_HOST_URL", "")
    if not image_host_url:
        logger.warning(
            "IMAGE_HOST_URL is not set. "
            "The Instagram API requires a publicly accessible image URL. "
            "See docs/DEPLOYMENT.md for options (ngrok, S3, NGINX)."
        )

    scheduler = InstagramScheduler(
        image_host_url=image_host_url,
        timezone=args.timezone,
    )

    caption_template = args.caption or os.getenv("CAPTION_TEMPLATE", "{title} #cybersecurity #infosec #security")

    logger.info("Publishing %d post(s) to Instagram…", len(posts))
    results = scheduler.schedule_posts(posts, caption_template=caption_template)

    success = sum(1 for r in results if "error" not in str(r.get("result", "")))
    logger.info("✅ %d/%d posts published successfully.", success, len(results))


# ------------------------------------------------------------------ #
# CLI
# ------------------------------------------------------------------ #

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Generate cybersecurity post images and optionally schedule them to Instagram.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--data", required=True, help="Path to Excel (.xlsx) or CSV data file")
    p.add_argument("--backgrounds", default="backgrounds/", help="Folder or single image for backgrounds")
    p.add_argument("--output", default="generated_posts/", help="Output folder for generated images")
    p.add_argument("--post", action="store_true", help="Publish images to Instagram after generating")
    p.add_argument("--feed", action="store_true", help="Post to Feed (default: Stories)")
    p.add_argument("--schedule", action="store_true", help="Use ScheduleTime column for scheduled posting")
    p.add_argument("--dry-run", action="store_true", help="Simulate posting without actual API calls")
    p.add_argument("--caption", default="", help="Caption template. Use {title} as placeholder.")
    p.add_argument("--watermark", default="", help="Watermark text on images (e.g. '@yourhandle')")
    p.add_argument("--timezone", default="Asia/Kolkata", help="Timezone for schedule times (default: Asia/Kolkata)")
    return p


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    try:
        run(args)
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    except Exception as exc:
        logger.exception("Fatal error: %s", exc)
        sys.exit(1)
