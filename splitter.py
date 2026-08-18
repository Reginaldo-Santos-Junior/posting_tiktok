"""Splits a source video into fixed-length clips using ffmpeg."""
import subprocess
import json
from pathlib import Path
from typing import List

import config


def get_duration_seconds(video_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(video_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def split_video(video_path: Path, job_id: int,
                 clip_length: int = None) -> List[Path]:
    clip_length = clip_length or config.CLIP_LENGTH_SECONDS
    duration = get_duration_seconds(video_path)
    num_clips = int(duration // clip_length) + (1 if duration % clip_length else 0)

    out_paths = []
    job_clip_dir = config.CLIPS_DIR / f"job_{job_id}"
    job_clip_dir.mkdir(parents=True, exist_ok=True)

    for i in range(num_clips):
        start = i * clip_length
        out_path = job_clip_dir / f"clip_{i:03d}.mp4"
        cmd = [
            "ffmpeg", "-y", "-ss", str(start), "-i", str(video_path),
            "-t", str(clip_length),
            "-c:v", "libx264", "-c:a", "aac",
            "-vf", "scale='min(1080,iw)':-2",  # cap width, keep aspect
            "-movflags", "+faststart",
            str(out_path),
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        out_paths.append(out_path)

    return out_paths
