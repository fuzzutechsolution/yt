"""Finds trending tech, Python, AI, Flutter, and Cybersecurity topics."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any

import requests
import yt_dlp

import config

YOUTUBE_COMPETITOR_QUERIES = [
    "python project tutorial 2026",
    "flutter app project tutorial",
    "python cybersecurity project",
    "ai agent python automation",
]

# FuzzuTech niche keywords with affinity weights
NICHE_WEIGHTS = {
    "python": 3.0,
    "flutter": 3.0,
    "ai": 2.8,
    "agent": 2.8,
    "agents": 2.8,
    "cyber": 2.8,
    "security": 2.6,
    "hacker": 2.5,
    "hacking": 2.5,
    "password": 2.4,
    "scanner": 2.4,
    "automation": 2.8,
    "automate": 2.8,
    "gemini": 2.4,
    "llm": 2.3,
    "openai": 2.1,
    "claude": 2.1,
    "mcp": 2.2,
    "api": 1.9,
    "app": 1.9,
    "mobile": 1.8,
    "dart": 2.4,
    "upi": 2.5,
    "qr": 2.3,
    "scam": 2.5,
    "phishing": 2.5,
    "dsa": 1.8,
    "algorithm": 1.7,
    "developer": 1.5,
    "coding": 1.8,
    "github": 1.7,
    "terminal": 1.6,
}

# Evergreen high-CTR fallback ideas tailored to FuzzuTech
FALLBACK_TOPICS = [
    {
        "title": "Python Se Fake Wi-Fi & Phishing Link Kaise Pakde? (60 Sec Guide)",
        "source": "curated_fallback",
        "score": 8.5,
        "pillar": "Python Cybersecurity",
        "recommended_format": "short",
    },
    {
        "title": "AI Agents 2026: Apne Laptop Ka Kaam Automatically Kaise Karwayein?",
        "source": "curated_fallback",
        "score": 8.3,
        "pillar": "AI Automation",
        "recommended_format": "short",
    },
    {
        "title": "Build a Modern Flutter Expense Tracker App with Local Storage",
        "source": "curated_fallback",
        "score": 8.2,
        "pillar": "Flutter App Build",
        "recommended_format": "long",
    },
]


def _score_topic(title: str, engagement: float, winning_keywords: list[str]) -> float:
    text = title.lower()
    score = 0.0
    for kw, weight in NICHE_WEIGHTS.items():
        if kw in text:
            score += weight
    for kw in winning_keywords:
        if kw.lower() in text:
            score += 1.5
    # Gentle engagement boost
    score += min(3.0, engagement / 120.0)
    return round(score, 2)


def _fetch_devto_topics(limit: int = 20) -> list[dict[str, Any]]:
    topics = []
    for tag in ("python", "flutter", "ai", "cybersecurity"):
        try:
            resp = requests.get(
                "https://dev.to/api/articles",
                params={"tag": tag, "top": 7, "per_page": max(5, limit // 4)},
                timeout=8,
            )
            if resp.status_code != 200:
                continue
            for item in resp.json():
                topics.append({
                    "title": item.get("title", "").strip(),
                    "source": f"dev.to/{tag}",
                    "url": item.get("url", ""),
                    "engagement": float(item.get("positive_reactions_count") or 0),
                })
        except Exception:
            continue
    return topics


def _fetch_hackernews_topics(limit: int = 20) -> list[dict[str, Any]]:
    topics = []
    try:
        ids_resp = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json", timeout=8
        )
        if ids_resp.status_code != 200:
            return topics
        story_ids = ids_resp.json()[:limit]
        for sid in story_ids:
            try:
                r = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=5
                )
                if r.status_code == 200:
                    data = r.json() or {}
                    title = (data.get("title") or "").strip()
                    if title:
                        topics.append({
                            "title": title,
                            "source": "hackernews",
                            "url": data.get("url", ""),
                            "engagement": float(data.get("score") or 0),
                        })
            except Exception:
                continue
    except Exception:
        pass
    return topics


def _fetch_youtube_competitor_trends(per_query: int = 8) -> list[dict[str, Any]]:
    """Scan trending competitor YouTube videos in FuzzuTech's niche (metadata only, no downloads)."""
    topics = []
    opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
    }
    for query in YOUTUBE_COMPETITOR_QUERIES:
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(f"ytsearch{per_query}:{query}", download=False)
                for entry in (info.get("entries") or []):
                    title = (entry.get("title") or "").strip()
                    views = float(entry.get("view_count") or 0)
                    if not title:
                        continue
                    # Ignore FuzzuTech's own channel so we learn from OTHER channels
                    channel = (entry.get("channel") or entry.get("uploader") or "").lower()
                    if "fuzzutech" in channel:
                        continue
                    topics.append({
                        "title": title,
                        "source": f"youtube/{channel or 'competitor'}",
                        "url": f"https://www.youtube.com/watch?v={entry.get('id', '')}",
                        "engagement": views / 150.0,  # normalize large YT view counts
                        "views": int(views),
                    })
        except Exception:
            continue
    return topics


def _load_used_topics() -> set[str]:
    path = config.DATA_DIR / "used_topics.json"
    if not path.exists():
        return set()
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        return {str(t).strip().lower() for t in items}
    except Exception:
        return set()


def _record_used_topic(title: str) -> None:
    path = config.DATA_DIR / "used_topics.json"
    used = list(_load_used_topics())
    key = title.strip().lower()
    if key and key not in used:
        used.append(key)
    path.write_text(json.dumps(used[-200:], indent=2, ensure_ascii=False), encoding="utf-8")


def _load_existing_channel_titles(channel_report: dict[str, Any] | None) -> list[str]:
    """Pull FuzzuTech's existing uploaded titles so we NEVER duplicate a video already on the channel."""
    titles: list[str] = []
    if not channel_report:
        return titles
    for key in ("top_long_videos", "recent_shorts"):
        for item in channel_report.get(key) or []:
            t = str(item.get("title") or "").strip().lower()
            if t:
                titles.append(t)
    return titles


def _is_duplicate_topic(candidate: str, used_topics: set[str], existing_titles: list[str]) -> bool:
    cand = candidate.strip().lower()
    if cand in used_topics:
        return True
    # Check 4-word stem overlap against existing FuzzuTech videos & used topics
    cand_words = [w for w in cand.replace("-", " ").split() if len(w) >= 3]
    if len(cand_words) >= 3:
        prefix = " ".join(cand_words[:4])
        for old in list(used_topics) + existing_titles:
            if prefix in old:
                return True
    return False


def find_trending_topics(channel_report: dict[str, Any] | None = None, top_k: int = 10) -> list[dict[str, Any]]:
    """Fetch, score, and rank UNIQUE trending topics (never repeats previously used ideas!)."""
    winning_keywords = (channel_report or {}).get("winning_keywords", [])
    used_topics = _load_used_topics()
    existing_titles = _load_existing_channel_titles(channel_report)
    raw = (
        _fetch_youtube_competitor_trends(per_query=8)
        + _fetch_devto_topics(limit=24)
        + _fetch_hackernews_topics(limit=16)
    )

    seen: set[str] = set()
    scored: list[dict[str, Any]] = []
    for item in raw:
        title = item["title"]
        key = title.lower()
        if not title or key in seen or _is_duplicate_topic(title, used_topics, existing_titles):
            continue
        seen.add(key)
        score = _score_topic(title, item.get("engagement", 0.0), winning_keywords)
        if score >= 2.0:
            scored.append({
                "title": title,
                "source": item["source"],
                "url": item.get("url", ""),
                "engagement": item.get("engagement", 0.0),
                "score": score,
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    results = scored[:top_k] if scored else FALLBACK_TOPICS
    if results:
        _record_used_topic(results[0]["title"])

    payload = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "top_topics": results,
    }
    out_path = config.DATA_DIR / "trending_topics.json"
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


if __name__ == "__main__":
    topics = find_trending_topics()
    print(json.dumps(topics, indent=2, ensure_ascii=False))
