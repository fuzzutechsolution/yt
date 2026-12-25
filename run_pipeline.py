"""End-to-end FREE YouTube + Blogger + GitHub + Instagram Automation for FuzzuTech.

Usage:
  python run_pipeline.py                          # Default: LONG (16:9) 4K watch-hours coding video
  python run_pipeline.py --format short           # Short (9:16) + same video ready for Instagram Reels
  python run_pipeline.py --topic "Python Scam Link Scanner"
  python run_pipeline.py --upload                 # Upload YouTube (requires client_secrets.json)
  python run_pipeline.py --publish-github         # Auto git push code to fuzzutechsolution/yt
  python run_pipeline.py --publish-blogger        # Auto draft/post to Blogger 5868977856831527686
  python run_pipeline.py --all-publish            # YouTube + GitHub + Blogger together
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from blogger_publisher import generate_blog_post_html, publish_to_blogger
from channel_analyzer import analyze_channel
import config
from content_planner import create_content_plan
from github_publisher import export_code_bundle, push_to_github
from instagram_publisher import create_instagram_reel
from thumbnail_generator import generate_thumbnail
from trend_finder import find_trending_topics
from video_generator import generate_video
from youtube_uploader import upload_video


def _write_report(
    run_dir: Path,
    channel_report: dict,
    plan: dict,
    video_info: dict,
    gh_info: dict,
    ig_info: dict,
    publish_results: dict,
) -> Path:
    top_videos = "\n".join(
        f"- {v['title']} ({v['views']} views, {v['duration_sec']}s)"
        for v in channel_report.get("top_long_videos", [])[:3]
    )
    md = f"""# FuzzuTech 4K-Watch-Hours Automation Report

## 1. Channel Analysis (`{config.CHANNEL_HANDLE}`)
- **Goal:** 4,000 Watch Hours (Subs already crossed 1,000!)
- **Long Videos Scanned:** {channel_report.get('total_long_videos_scanned')}
- **Shorts Scanned:** {channel_report.get('total_shorts_scanned')}
- **Avg Long Video Views:** {channel_report.get('avg_long_video_views')}
- **Winning Keywords:** {', '.join(channel_report.get('winning_keywords', [])[:10])}
- **Top Performing Videos:**
{top_videos}

## 2. Selected Topic & Video Plan
- **Topic:** {plan['source_topic']['title']} (`{plan['source_topic']['source']}`, score `{plan['source_topic']['score']}`)
- **Format:** `{plan['format'].upper()}` ({video_info['resolution']})
- **Duration Strategy:** {plan['recommended_duration']}
- **Rendered Duration:** {video_info['duration_sec']}s
- **Effects:** {video_info.get('effects', 'N/A')}
- **Playlist / End Screen Suggestion:** {plan.get('playlist_suggestion', 'N/A')}
- **Engine:** `{plan['planner_engine']}` (100% FREE — ₹0 API cost)

## 3. Viral Publish Time & BGM
- **Viral Publish Time:** **{plan['publish_schedule']['publish_ist']}** ({plan['publish_schedule']['reason']})
- **BGM Mood:** {plan['bgm']['mood']}
- **Audio Library Search:** {plan['bgm']['suggested_search']}

## 4. SEO Metadata
- **Title:** {plan['video_title']}
- **Tags:** {', '.join(plan.get('tags', []))}
- **Hashtags:** {' '.join(plan.get('hashtags', []))}

## 5. Multi-Platform Package (Generated Files)
- **YouTube Video:** `video.mp4`
- **Thumbnail (1280x720):** `thumbnail.jpg`
- **Dynamic Subtitles:** `captions.srt`
- **Instagram Reel (9:16):** `instagram_reel.mp4` ({ig_info['mode']}, {ig_info['duration_sec']}s)
- **Instagram Caption:** `instagram_caption.txt`
- **Runnable Source Code:** `{gh_info['code_path']}`
- **GitHub Target:** {gh_info['expected_github_url']}
- **Blogger HTML Post:** `blog_post.html` (Blog ID `{config.BLOGGER_BLOG_ID}`)

## 6. Publish Status
```json
{json.dumps(publish_results, indent=2, ensure_ascii=False)}
```
"""
    report_path = run_dir / "REPORT.md"
    report_path.write_text(md, encoding="utf-8")
    return report_path


def run_pipeline(
    forced_format: str | None = None,
    custom_topic: str | None = None,
    do_upload_yt: bool = False,
    do_push_github: bool = False,
    do_publish_blogger: bool = False,
) -> Path:
    print("\n=== FuzzuTech 4K-Watch-Hours Automation Studio (100% FREE) ===\n")

    # 1. Analyze channel
    print("[1/7] Analyzing @fuzzutech channel...")
    channel_report = analyze_channel()
    print(f"      Top keywords: {', '.join(channel_report['winning_keywords'][:6])}")

    # 2. Find trending topic
    if custom_topic:
        print(f"[2/7] Using custom topic: {custom_topic}")
        selected_topic = {"title": custom_topic, "source": "user_custom", "score": 10.0}
    else:
        print("[2/7] Finding trending Python/Flutter/AI/CyberSec topics...")
        topics = find_trending_topics(channel_report=channel_report, top_k=8)
        selected_topic = topics[0]
        print(f"      Top pick: {selected_topic['title']} (score {selected_topic['score']}, {selected_topic['source']})")

    # 3. Content plan + runnable code
    print("[3/7] Planning 4K-watch-hours coding video, BGM, SEO, viral time & real code...")
    plan = create_content_plan(selected_topic, channel_report=channel_report, forced_format=forced_format)
    print(f"      Format: {plan['format'].upper()} | Title: {plan['video_title']}")
    print(f"      Viral Publish Time: {plan['publish_schedule']['publish_ist']}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = config.OUTPUT_DIR / f"{stamp}_{plan['slug']}"
    run_dir.mkdir(parents=True, exist_ok=True)

    # 4. Code bundle + Thumbnail
    print("[4/7] Exporting runnable source code & generating high-CTR thumbnail...")
    gh_info = export_code_bundle(plan, run_dir)
    thumb_path = generate_thumbnail(plan, run_dir / "thumbnail.jpg")
    print(f"      Code: {gh_info['code_path']}")
    print(f"      Thumbnail: {thumb_path}")

    # 5. Upgraded Video (xfade transitions + motion + vignette + dynamic ASS subtitles)
    print("[5/7] Rendering attractive video (transitions + motion FX + dynamic subtitles + BGM)...")
    video_info = generate_video(plan, run_dir)
    print(f"      Saved: {video_info['video_path']} ({video_info['duration_sec']}s)")

    # 6. Instagram Reel (same video for Short, or 40s 9:16 highlight clip for Long) + Blogger HTML
    print("[6/7] Creating Instagram Reel clip & SEO Blogger HTML post...")
    ig_info = create_instagram_reel(
        source_video=Path(video_info["video_path"]),
        plan=plan,
        run_dir=run_dir,
        video_duration_sec=video_info["duration_sec"],
    )
    print(f"      Instagram Reel: {ig_info['reel_path']} ({ig_info['mode']}, {ig_info['duration_sec']}s)")

    # 7. Optional Auto-Publish (YouTube + GitHub + Blogger)
    publish_results: dict = {
        "youtube": "skipped (add client_secrets.json and pass --upload)",
        "github": "ready (pass --publish-github to auto push)",
        "blogger": "ready (pass --publish-blogger to auto post)",
        "instagram": "reel ready (set IG_USER_ID & IG_ACCESS_TOKEN for Graph API auto-upload)",
    }
    youtube_url: str | None = None

    failed_uploads: list[str] = []
    if do_upload_yt or config.AUTO_UPLOAD_ENABLED:
        print("[7/7] Uploading to YouTube...")
        try:
            yt_res = upload_video(Path(video_info["video_path"]), thumb_path, plan)
            publish_results["youtube"] = yt_res
            youtube_url = yt_res.get("video_url")
            print(f"      YOUTUBE SUCCESS: {youtube_url} (status={yt_res.get('privacy_status')}, scheduled={yt_res.get('scheduled_publish_at_utc')})")
        except Exception as exc:
            print(f"      YOUTUBE UPLOAD FAILED: {exc}")
            publish_results["youtube"] = {"error": str(exc)}
            failed_uploads.append(f"youtube: {exc}")

    blog_html_path = generate_blog_post_html(plan, run_dir, gh_info, youtube_url=youtube_url)

    if do_push_github:
        print("      Pushing code to GitHub fuzzutechsolution/yt...")
        try:
            publish_results["github"] = push_to_github(plan, Path(gh_info["bundle_dir"]))
        except Exception as exc:
            print(f"      GITHUB PUSH FAILED: {exc}")
            publish_results["github"] = {"error": str(exc)}
            failed_uploads.append(f"github: {exc}")

    if do_publish_blogger:
        print(f"      Scheduling viral SEO post on Blogger Blog ID {config.BLOGGER_BLOG_ID}...")
        try:
            bl_res = publish_to_blogger(plan, blog_html_path, is_draft=False)
            publish_results["blogger"] = bl_res
            print(f"      BLOGGER SUCCESS: {bl_res.get('url')} ({bl_res.get('status')}, for={bl_res.get('scheduled_for')})")
        except Exception as exc:
            print(f"      BLOGGER PUBLISH FAILED: {exc}")
            publish_results["blogger"] = {"error": str(exc)}
            failed_uploads.append(f"blogger: {exc}")

    metadata = {
        "channel_analysis": channel_report,
        "content_plan": plan,
        "video": video_info,
        "github": gh_info,
        "instagram": ig_info,
        "blog_html_path": str(blog_html_path),
        "thumbnail_path": str(thumb_path),
        "publish_results": publish_results,
    }
    (run_dir / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path = _write_report(run_dir, channel_report, plan, video_info, gh_info, ig_info, publish_results)

    print(f"\nDONE! Complete multi-platform package saved in:\n  {run_dir}")
    print(f"Report: {report_path}\n")
    if failed_uploads:
        raise RuntimeError("One or more platform publishes failed: " + " | ".join(failed_uploads))
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="FuzzuTech 4K-Watch-Hours Multi-Platform Automation")
    parser.add_argument("--format", choices=["short", "long"], default=None, help="Override default LONG (16:9) mode")
    parser.add_argument("--topic", type=str, default=None, help="Custom coding topic")
    parser.add_argument("--upload", action="store_true", help="Upload to YouTube via Data API v3")
    parser.add_argument("--publish-github", action="store_true", help="Push project code to fuzzutechsolution/yt")
    parser.add_argument("--publish-blogger", action="store_true", help="Post HTML guide to Blogger 5868977856831527686")
    parser.add_argument("--all-publish", action="store_true", help="Run YouTube + GitHub + Blogger publishing")
    args = parser.parse_args()

    do_yt = args.upload or args.all_publish
    do_gh = args.publish_github or args.all_publish
    do_bl = args.publish_blogger or args.all_publish
    run_pipeline(
        forced_format=args.format,
        custom_topic=args.topic,
        do_upload_yt=do_yt,
        do_push_github=do_gh,
        do_publish_blogger=do_bl,
    )


if __name__ == "__main__":
    main()
