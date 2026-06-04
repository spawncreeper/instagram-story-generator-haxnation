"""
Instagram Story Scheduler
Posts generated images to Instagram via the Graph API.
Supports immediate posting and scheduled (queued) posting.
"""

import os
import time
import json
import logging
import datetime
from pathlib import Path
from typing import Optional, List, Dict
from zoneinfo import ZoneInfo

import requests

logger = logging.getLogger(__name__)


class InstagramScheduler:
    """
    Schedules and publishes Instagram Stories / Feed posts via the
    Meta Graph API (v19+).

    Requirements
    ------------
    - A Facebook Page linked to an Instagram Professional Account
    - A long-lived Page Access Token with permissions:
        instagram_basic, instagram_content_publish, pages_read_engagement
    - The Instagram Business Account ID (numeric string)

    Environment Variables
    ---------------------
    IG_ACCESS_TOKEN   : Long-lived user/page access token
    IG_ACCOUNT_ID     : Instagram Business Account numeric ID
    """

    BASE_URL = "https://graph.facebook.com/v19.0"

    def __init__(
        self,
        access_token: Optional[str] = None,
        account_id: Optional[str] = None,
        image_host_url: Optional[str] = None,
        timezone: str = "Asia/Kolkata",
    ):
        self.access_token = access_token or os.environ["IG_ACCESS_TOKEN"]
        self.account_id = account_id or os.environ["IG_ACCOUNT_ID"]
        self.image_host_url = image_host_url or os.getenv("IMAGE_HOST_URL", "")
        self.tz = ZoneInfo(timezone)

        if not self.access_token:
            raise ValueError("IG_ACCESS_TOKEN is required.")
        if not self.account_id:
            raise ValueError("IG_ACCOUNT_ID is required.")

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def post_story_now(self, image_path: str, caption: str = "") -> Dict:
        """
        Immediately publish a single image as an Instagram Story.

        Parameters
        ----------
        image_path : local path to the PNG/JPG image
        caption    : optional caption / hashtags

        Returns the API response dict.
        """
        image_url = self._resolve_image_url(image_path)
        container_id = self._create_media_container(image_url, caption, is_story=True)
        result = self._publish_container(container_id)
        logger.info("Story posted successfully. Media ID: %s", result.get("id"))
        return result

    def post_feed_now(self, image_path: str, caption: str = "") -> Dict:
        """Immediately publish a single image to the Instagram Feed."""
        image_url = self._resolve_image_url(image_path)
        container_id = self._create_media_container(image_url, caption, is_story=False)
        result = self._publish_container(container_id)
        logger.info("Feed post published. Media ID: %s", result.get("id"))
        return result

    def schedule_posts(self, posts: List[Dict], caption_template: str = "") -> List[Dict]:
        """
        Post/schedule a list of generated posts.

        Each dict in `posts` should have:
          - path          : local image path
          - title         : post title (used in caption if no template)
          - schedule_time : ISO-8601 string or empty (post immediately)

        Returns a list of result dicts.
        """
        results = []
        for post in posts:
            path = post["path"]
            title = post.get("title", "")
            schedule_time = post.get("schedule_time", "")
            caption = caption_template.format(title=title) if caption_template else title

            if schedule_time:
                result = self._scheduled_post(path, caption, schedule_time)
            else:
                result = self.post_story_now(path, caption)

            results.append({"path": path, "result": result})
            # Respect API rate limits
            time.sleep(1.5)

        return results

    def check_token_expiry(self) -> Dict:
        """Inspect the current token's metadata (expiry, scopes, etc.)."""
        resp = requests.get(
            f"{self.BASE_URL}/debug_token",
            params={
                "input_token": self.access_token,
                "access_token": self.access_token,
            },
        )
        resp.raise_for_status()
        return resp.json().get("data", {})

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    def _resolve_image_url(self, image_path: str) -> str:
        """
        Convert a local path to a publicly accessible URL.
        If IMAGE_HOST_URL is set, constructs the URL from it.
        Otherwise, expects image_path to already be a URL.
        """
        if image_path.startswith("http"):
            return image_path
        if not self.image_host_url:
            raise ValueError(
                "IMAGE_HOST_URL must be set to serve local images to the Instagram API. "
                "See docs/DEPLOYMENT.md for options."
            )
        filename = Path(image_path).name
        return f"{self.image_host_url.rstrip('/')}/{filename}"

    def _create_media_container(self, image_url: str, caption: str, is_story: bool) -> str:
        """Step 1: Create a media container and return its ID."""
        payload = {
            "image_url": image_url,
            "caption": caption,
            "access_token": self.access_token,
        }
        if is_story:
            payload["media_type"] = "STORIES"

        resp = requests.post(
            f"{self.BASE_URL}/{self.account_id}/media",
            data=payload,
        )
        self._raise_for_api_error(resp)
        container_id = resp.json()["id"]
        logger.debug("Created media container: %s", container_id)

        # Poll until container is ready (status: FINISHED)
        self._wait_for_container(container_id)
        return container_id

    def _wait_for_container(self, container_id: str, retries: int = 10, delay: float = 3.0):
        """Poll container status until FINISHED or raise on ERROR."""
        for attempt in range(retries):
            resp = requests.get(
                f"{self.BASE_URL}/{container_id}",
                params={
                    "fields": "status_code",
                    "access_token": self.access_token,
                },
            )
            self._raise_for_api_error(resp)
            status = resp.json().get("status_code", "")
            if status == "FINISHED":
                return
            if status == "ERROR":
                raise RuntimeError(f"Media container {container_id} failed to process.")
            logger.debug("Container status: %s (attempt %d)", status, attempt + 1)
            time.sleep(delay)
        raise TimeoutError(f"Container {container_id} not ready after {retries} attempts.")

    def _publish_container(self, container_id: str) -> Dict:
        """Step 2: Publish the media container."""
        resp = requests.post(
            f"{self.BASE_URL}/{self.account_id}/media_publish",
            data={
                "creation_id": container_id,
                "access_token": self.access_token,
            },
        )
        self._raise_for_api_error(resp)
        return resp.json()

    def _scheduled_post(self, image_path: str, caption: str, schedule_time: str) -> Dict:
        """
        Wait until a specific local time, then publish a Story.

        Instagram Story containers expire, so this scheduler creates and
        publishes the container at posting time instead of pre-creating it.

        schedule_time : ISO-8601 string, e.g. "2025-03-15T09:00:00"
        """
        try:
            dt = datetime.datetime.fromisoformat(schedule_time)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=self.tz)
            dt = dt.astimezone(self.tz)
        except ValueError as exc:
            raise ValueError(f"Invalid schedule_time format: {schedule_time}") from exc

        now = datetime.datetime.now(self.tz)
        wait_seconds = (dt - now).total_seconds()
        if wait_seconds > 0:
            logger.info("Waiting until %s to publish Story.", dt.isoformat())
            time.sleep(wait_seconds)
        else:
            logger.warning("Schedule time %s is in the past; publishing immediately.", schedule_time)

        return self.post_story_now(image_path, caption)

    @staticmethod
    def _raise_for_api_error(response: requests.Response):
        """Raise a descriptive error if the API returned an error."""
        try:
            response.raise_for_status()
        except requests.HTTPError:
            try:
                err = response.json().get("error", {})
                msg = err.get("message", response.text)
                code = err.get("code", response.status_code)
                raise RuntimeError(f"Instagram API error {code}: {msg}") from None
            except (json.JSONDecodeError, AttributeError):
                raise RuntimeError(f"HTTP {response.status_code}: {response.text}") from None
