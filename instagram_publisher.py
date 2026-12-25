"""Prepares Instagram Reel (same video for Shorts, or 9:16 main clip for Long videos).

Also includes a FREE Instagram Graph API uploader when IG_USER_ID & IG_ACCESS_TOKEN are set.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from typing import Any

import requests

import config


def _escape_drawtext(text: str) -> str:
    return text.replace("\\", r"\\").replace(":", r"\:").replace("'", r"\'")


def create_instagram_reel(
    source_video: Path,
    plan: dict[str, Any],
    run_dir: Path,
    video_duration_sec: float,
    clip_seconds: float = 40.0,
) -> dict[str, Any]:
    """Short -> reuse exact 9:16 video; Long -> extract 40s main highlight clip into 9:16 Reel."""
    out_reel = run_dir / "instagram_reel.mp4"
    fmt = plan.get("format", "long")

    if fmt == "short":
        shutil.copy2(source_video, out_reel)
        mode = "same_as_short"
        reel_dur = round(video_duration_sec, 2)
    else:
        # Take the strongest opening/core clip (max 40s) and convert 16:9 -> sleek 9:16 Reel
        target_dur = min(clip_seconds, max(8.0, video_duration_sec))
        hook_text = _escape_drawtext("WATCH FULL VIDEO ON @FUZZUTECH")
        sub_text = _escape_drawtext("SOURCE CODE: GITHUB + BLOGGER")
        font_candidates = [
            Path(r"C:\Windows\Fonts\segoeuib.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ]
        chosen_font = next((str(p) for p in font_candidates if p.exists()), "")
        font_opt = f"fontfile='{chosen_font.replace(chr(92), '/').replace(':', chr(92)+':')}':" if chosen_font else ""

        filter_complex = (
            "[0:v]split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=26:4,eq=brightness=-0.22[bgblur];"
            "[fg]scale=1040:-2[fgscaled];"
            f"[bgblur][fgscaled]overlay=(W-w)/2:(H-h)/2,"
            f"drawtext={font_opt}text='{hook_text}':fontcolor=0x00E5FF:fontsize=42:x=(w-text_w)/2:y=240:box=1:boxcolor=0x080D1C@0.85:boxborderw=18,"
            f"drawtext={font_opt}text='{sub_text}':fontcolor=0xFFC400:fontsize=34:x=(w-text_w)/2:y=1580:box=1:boxcolor=0x080D1C@0.85:boxborderw=16,"
            "format=yuv420p[vout]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-ss", "0", "-t", f"{target_dur:.2f}",
                "-i", str(source_video),
                "-filter_complex", filter_complex,
                "-map", "[vout]", "-map", "0:a",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart",
                str(out_reel),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        mode = "highlight_clip_from_long"
        reel_dur = round(target_dur, 2)

    hashtags = " ".join(plan.get("hashtags", ["#FuzzuTech", "#Coding", "#Python"]))
    caption = (
        f"{plan.get('video_title', 'FuzzuTech Coding Project')}\n\n"
        f"Source Code (GitHub): {config.GITHUB_REPO_URL}\n"
        f"Full Tutorial on YouTube: {config.CHANNEL_HANDLE}\n\n"
        f"Save this Reel & follow {config.CHANNEL_HANDLE} for daily coding projects!\n\n"
        f"{hashtags} #Reels #TechReels #Programming"
    )
    caption_path = run_dir / "instagram_caption.txt"
    caption_path.write_text(caption, encoding="utf-8")

    return {
        "reel_path": str(out_reel),
        "caption_path": str(caption_path),
        "mode": mode,
        "duration_sec": reel_dur,
        "resolution": "1080x1920",
    }


def upload_reel_via_graph_api(public_video_url: str, caption: str) -> dict[str, Any]:
    """Publish a Reel via Instagram Graph API (requires IG Business/Creator account + public video URL)."""
    if not config.IG_USER_ID or not config.IG_ACCESS_TOKEN:
        raise ValueError("Missing IG_USER_ID or IG_ACCESS_TOKEN in .env")

    base = f"https://graph.facebook.com/v21.0/{config.IG_USER_ID}"
    create_resp = requests.post(
        f"{base}/media",
        data={
            "media_type": "REELS",
            "video_url": public_video_url,
            "caption": caption,
            "access_token": config.IG_ACCESS_TOKEN,
        },
        timeout=20,
    )
    create_data = create_resp.json()
    if "id" not in create_data:
        raise RuntimeError(f"Instagram container creation failed: {create_data}")

    creation_id = create_data["id"]
    pub_resp = requests.post(
        f"{base}/media_publish",
        data={"creation_id": creation_id, "access_token": config.IG_ACCESS_TOKEN},
        timeout=20,
    )
    return pub_resp.json()
