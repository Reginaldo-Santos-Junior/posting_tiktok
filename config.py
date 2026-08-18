import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent

DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "automation.db"))
CLIPS_DIR = Path(os.getenv("CLIPS_DIR", str(BASE_DIR / "clips")))
DOWNLOADS_DIR = Path(os.getenv("DOWNLOADS_DIR", str(BASE_DIR / "downloads")))
CLIP_LENGTH_SECONDS = int(os.getenv("CLIP_LENGTH_SECONDS", "60"))
POST_INTERVAL_MINUTES = int(os.getenv("POST_INTERVAL_MINUTES", "120"))
PUBLIC_CLIP_BASE_URL = os.getenv("PUBLIC_CLIP_BASE_URL", "")

IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
IG_BUSINESS_ACCOUNT_ID = os.getenv("IG_BUSINESS_ACCOUNT_ID", "")

TIKTOK_ACCESS_TOKEN = os.getenv("TIKTOK_ACCESS_TOKEN", "")
TIKTOK_OPEN_ID = os.getenv("TIKTOK_OPEN_ID", "")

CLIPS_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

# Only sources you have rights to use. Keep this allowlist explicit rather
# than allowing arbitrary "download any video" behavior.
ALLOWED_SOURCE_DOMAINS = [
    "archive.org",          # public domain film archive
    "commons.wikimedia.org",
    # add your own licensed CDN / client domains here
]
