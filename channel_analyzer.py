"""Live channel analyzer for FuzzuTech using yt-dlp (no API key needed)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
import re
from typing import Any

import yt_dlp

import config

STOP_WORDS = {
    "the", "and", "for", "with", "this", "that", "your", "from", "into", "using",
    "build", "make", "kaise", "kare", "kya", "hai", "aur", "mein", "just", "full",
    "complete", "guide", "beginner", "beginners", "episode", "tutorial", "course",
    "explained", "youtube", "shorts", "coding", "tech", "learn", "start", "today",
    "modern", "beautiful", "fuzzutech", "app", "code", "2025", "2026", "part", "zero",
    "hero", "what", "how", "why", "can", "will", "not", "are", "you", "our", "all",
}


def _extract_entries(url: str, max_items: int = 25) -> list[dict[str, Any]]:
    opts = {
        "extract_flat": True,
        "playlistend": max_items,
        "quiet": True,
        "no_warnings": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return list(info.get("entries") or [])
    except Exception as exc:
        print(f"[channel_analyzer] Warning: failed to fetch {url}: {exc}")
        return []


def _tokenize_title(title: str) -> list[str]:
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", title.lower())
    return [w for w in clean.split() if len(w) >= 3 and w not in STOP_WORDS]


def analyze_channel(channel_url: str | None = None) -> dict[str, Any]:
    """Fetch and analyze FuzzuTech videos & shorts, saving a JSON report."""
    base_url = (channel_url or config.CHANNEL_URL).rstrip("/")
    videos_raw = _extract_entries(f"{base_url}/videos", max_items=30)
    shorts_raw = _extract_entries(f"{base_url}/shorts", max_items=20)

    videos = []
    for entry in videos_raw:
        if not entry or not entry.get("title"):
            continue
        videos.append({
            "id": entry.get("id"),
            "title": entry.get("title"),
            "views": int(entry.get("view_count") or 0),
            "duration_sec": int(entry.get("duration") or 0),
            "url": f"https://www.youtube.com/watch?v={entry.get('id')}",
        })

    shorts = []
    for entry in shorts_raw:
        if not entry or not entry.get("title"):
            continue
        shorts.append({
            "id": entry.get("id"),
            "title": entry.get("title"),
            "views": int(entry.get("view_count") or 0),
            "url": f"https://www.youtube.com/shorts/{entry.get('id')}",
        })

    videos_sorted = sorted(videos, key=lambda v: v["views"], reverse=True)
    total_views = sum(v["views"] for v in videos)
    avg_views = round(total_views / len(videos), 1) if videos else 0.0

    # Weighted keyword score based on views
    topic_weights: Counter[str] = Counter()
    for v in videos:
        weight = max(1, v["views"] // 25)
        for token in _tokenize_title(v["title"]):
            topic_weights[token] += weight
    for s in shorts:
        for token in _tokenize_title(s["title"]):
            topic_weights[token] += 1

    # Detect best-performing duration bucket
    buckets: dict[str, list[int]] = {
        "under_5_min": [],
        "5_to_15_min": [],
        "15_to_40_min": [],
        "over_40_min": [],
    }
    for v in videos:
        d = v["duration_sec"]
        if d <= 0:
            continue
        if d < 300:
            buckets["under_5_min"].append(v["views"])
        elif d < 900:
            buckets["5_to_15_min"].append(v["views"])
        elif d < 2400:
            buckets["15_to_40_min"].append(v["views"])
        else:
            buckets["over_40_min"].append(v["views"])

    bucket_avg = {
        name: round(sum(vals) / len(vals), 1) if vals else 0.0
        for name, vals in buckets.items()
    }
    best_bucket = max(bucket_avg, key=bucket_avg.get) if bucket_avg else "5_to_15_min"

    report = {
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "channel_name": config.CHANNEL_NAME,
        "channel_url": base_url,
        "total_long_videos_scanned": len(videos),
        "total_shorts_scanned": len(shorts),
        "avg_long_video_views": avg_views,
        "top_long_videos": videos_sorted[:5],
        "recent_shorts": shorts[:5],
        "winning_keywords": [kw for kw, _ in topic_weights.most_common(12)],
        "duration_bucket_avg_views": bucket_avg,
        "best_duration_bucket": best_bucket,
        "content_pillars": [
            "Python Cybersecurity & Utility Projects",
            "Flutter & Dart Mobile App Builds",
            "AI Tools, Agents & Automation",
            "Quick Tech Curiosity & Coding Logic Shorts",
        ],
    }

    out_path = config.DATA_DIR / "channel_analysis.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    data = analyze_channel()
    print(json.dumps(data, indent=2, ensure_ascii=False))
