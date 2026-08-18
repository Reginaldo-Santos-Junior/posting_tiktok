"""
Posts a Reel to Instagram via the Meta Graph API.

Requires:
  - IG account converted to Business/Creator and linked to a Facebook Page
  - A Meta developer app with the instagram_content_publish permission
    (goes through App Review for non-test users)
  - IG_ACCESS_TOKEN, IG_BUSINESS_ACCOUNT_ID in .env
  - The clip must be reachable at a PUBLIC url (public_url on the Clip row)

Flow: create a media container pointing at the video URL -> poll until
Meta finishes processing it -> publish the container.
"""
import time
import requests

import config

GRAPH_URL = "https://graph.facebook.com/v20.0"


class InstagramPostError(Exception):
    pass


def post_reel(video_public_url: str, caption: str) -> str:
    if not config.IG_ACCESS_TOKEN or not config.IG_BUSINESS_ACCOUNT_ID:
        raise InstagramPostError("Missing IG_ACCESS_TOKEN / IG_BUSINESS_ACCOUNT_ID in .env")

    # 1. Create container
    create_url = f"{GRAPH_URL}/{config.IG_BUSINESS_ACCOUNT_ID}/media"
    resp = requests.post(create_url, data={
        "media_type": "REELS",
        "video_url": video_public_url,
        "caption": caption,
        "access_token": config.IG_ACCESS_TOKEN,
    })
    resp.raise_for_status()
    container_id = resp.json()["id"]

    # 2. Poll status until FINISHED
    status_url = f"{GRAPH_URL}/{container_id}"
    for _ in range(30):  # up to ~5 min at 10s intervals
        status_resp = requests.get(status_url, params={
            "fields": "status_code",
            "access_token": config.IG_ACCESS_TOKEN,
        })
        status_resp.raise_for_status()
        status_code = status_resp.json().get("status_code")
        if status_code == "FINISHED":
            break
        if status_code == "ERROR":
            raise InstagramPostError(f"Container processing failed for {container_id}")
        time.sleep(10)
    else:
        raise InstagramPostError(f"Timed out waiting for container {container_id} to process")

    # 3. Publish
    publish_url = f"{GRAPH_URL}/{config.IG_BUSINESS_ACCOUNT_ID}/media_publish"
    publish_resp = requests.post(publish_url, data={
        "creation_id": container_id,
        "access_token": config.IG_ACCESS_TOKEN,
    })
    publish_resp.raise_for_status()
    return publish_resp.json()["id"]
