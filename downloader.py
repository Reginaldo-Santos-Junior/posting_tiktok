"""
Handles getting a source video onto disk before splitting.

Two paths only:
  1. A local file the user uploads (their own / licensed footage).
  2. A URL from an explicitly allowed public-domain / licensed source
     (see config.ALLOWED_SOURCE_DOMAINS).

This intentionally does NOT attempt to download from arbitrary video
sites or bypass any access/DRM controls.
"""
from pathlib import Path
from urllib.parse import urlparse
import shutil

import yt_dlp

import config


class DisallowedSourceError(Exception):
    pass


def is_allowed_url(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return any(host == d or host.endswith("." + d) for d in config.ALLOWED_SOURCE_DOMAINS)


def download_from_url(url: str, job_id: int) -> Path:
    if not is_allowed_url(url):
        raise DisallowedSourceError(
            f"'{url}' is not in the allowed source list "
            f"({', '.join(config.ALLOWED_SOURCE_DOMAINS)}). "
            "Add the domain to config.ALLOWED_SOURCE_DOMAINS only if you "
            "have the rights to use content from it."
        )

    out_template = str(config.DOWNLOADS_DIR / f"job_{job_id}.%(ext)s")
    ydl_opts = {
        "outtmpl": out_template,
        "format": "mp4/bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "quiet": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        # merged output is always .mp4 given merge_output_format above
        mp4_path = Path(filename).with_suffix(".mp4")
        return mp4_path if mp4_path.exists() else Path(filename)


def save_uploaded_file(uploaded_file, job_id: int) -> Path:
    """uploaded_file: a Streamlit UploadedFile object."""
    dest = config.DOWNLOADS_DIR / f"job_{job_id}_{uploaded_file.name}"
    with open(dest, "wb") as f:
        shutil.copyfileobj(uploaded_file, f)
    return dest
