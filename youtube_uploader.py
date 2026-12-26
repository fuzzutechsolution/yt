"""YouTube Data API v3 OAuth uploader & scheduler for FuzzuTech."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import config

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]


def _get_youtube_service():
    if not config.YOUTUBE_CLIENT_SECRETS.exists():
        raise FileNotFoundError(
            f"Missing OAuth file: {config.YOUTUBE_CLIENT_SECRETS}\n"
            "Download 'Desktop App' OAuth client JSON from Google Cloud Console "
            "(YouTube Data API v3 enabled) and save it as client_secrets.json."
        )

    creds: Credentials | None = None
    if config.YOUTUBE_TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(config.YOUTUBE_TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(config.YOUTUBE_CLIENT_SECRETS), SCOPES)
            creds = flow.run_local_server(port=0)
        config.YOUTUBE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_video(
    video_path: Path,
    thumbnail_path: Path,
    plan: dict[str, Any],
    privacy_status: str | None = None,
    schedule_publish: bool = True,
) -> dict[str, Any]:
    """Upload MP4 video + thumbnail + SEO metadata to FuzzuTech YouTube channel."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    youtube = _get_youtube_service()
    privacy = (privacy_status or config.UPLOAD_PRIVACY_STATUS).lower()
    if privacy not in ("private", "unlisted", "public"):
        privacy = "private"

    status_body: dict[str, Any] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": False,
    }
    publish_at = (plan.get("publish_schedule") or {}).get("publish_at_utc")
    # YouTube requires privacyStatus='private' when publishAt is set
    if schedule_publish and publish_at and privacy == "private":
        status_body["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": str(plan.get("video_title", "FuzzuTech Video"))[:100],
            "description": str(plan.get("description", ""))[:5000],
            "tags": [str(t) for t in (plan.get("tags") or [])][:30],
            "categoryId": "28",  # Science & Technology
            "defaultLanguage": "hi",
        },
        "status": status_body,
    }

    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[youtube_uploader] Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    print(f"[youtube_uploader] Uploaded! URL: {video_url}")

    # Attach custom thumbnail (works for verified YouTube channels)
    thumb_uploaded = False
    if thumbnail_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg"),
            ).execute()
            thumb_uploaded = True
            print("[youtube_uploader] Custom thumbnail attached.")
        except Exception as exc:
            print(f"[youtube_uploader] Warning: thumbnail upload failed: {exc}")

    # Post an engaging SEO comment (note: YouTube blocks comments on private videos until published)
    comment_posted = False
    slug = str(plan.get("slug", ""))
    gh_url = f"{config.GITHUB_REPO_URL}/tree/{config.GITHUB_BRANCH}/{slug}" if slug else config.GITHUB_REPO_URL
    tags_line = " ".join(plan.get("hashtags", ["#FuzzuTech", "#Python", "#Coding"]))
    seo_comment = (
        f"📂 Complete FREE Source Code (GitHub):\n{gh_url}\n\n"
        f"📝 Full Written Guide (Blogger):\nhttps://www.blogger.com/blog/posts/{config.BLOGGER_BLOG_ID}\n\n"
        f"👇 Comment \"CODE\" agar aapko koi error aaye ya next project kis topic par chahiye?\n"
        f"{tags_line}"
    )
    try:
        youtube.commentThreads().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "topLevelComment": {
                        "snippet": {
                            "textOriginal": seo_comment,
                        }
                    },
                }
            },
        ).execute()
        comment_posted = True
        print("[youtube_uploader] SEO comment posted successfully!")
    except Exception as exc:
        print(f"[youtube_uploader] Note: SEO comment skipped (YouTube disables comments on private/scheduled videos until live): {exc}")

    return {
        "video_id": video_id,
        "video_url": video_url,
        "privacy_status": privacy,
        "scheduled_publish_at_utc": status_body.get("publishAt"),
        "thumbnail_uploaded": thumb_uploaded,
        "seo_comment_posted": comment_posted,
        "seo_comment_draft": seo_comment,
    }
