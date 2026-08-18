"""
Posts a video to TikTok via the Content Posting API (direct post).

Requires:
  - A TikTok Developer app with the video.publish scope approved
  - A user access token obtained via TikTok's OAuth flow (TIKTOK_ACCESS_TOKEN)
  - The clip must be reachable at a PUBLIC url (video.init pulls it by URL)

Docs: https://developers.tiktok.com/doc/content-posting-api-get-started
"""
import requests

import config

INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"


class TikTokPostError(Exception):
    pass


def post_video(video_public_url: str, caption: str) -> str:
    if not config.TIKTOK_ACCESS_TOKEN:
        raise TikTokPostError("Missing TIKTOK_ACCESS_TOKEN in .env")

    headers = {
        "Authorization": f"Bearer {config.TIKTOK_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "post_info": {
            "title": caption,
            "privacy_level": "SELF_ONLY",  # flip to PUBLIC_TO_EVERYONE once verified
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
        },
        "source_info": {
            "source": "PULL_FROM_URL",
            "video_url": video_public_url,
        },
    }
    resp = requests.post(INIT_URL, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()
    if data.get("error", {}).get("code") not in (None, "ok"):
        raise TikTokPostError(str(data["error"]))
    return data["data"]["publish_id"]
