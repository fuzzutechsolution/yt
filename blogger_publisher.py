"""Generates SEO HTML blog posts & auto-publishes to Blogger Blog ID 5868977856831527686."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import config

BLOGGER_SCOPES = ["https://www.googleapis.com/auth/blogger"]


def _extract_youtube_id(youtube_url: str | None) -> str | None:
    if not youtube_url:
        return None
    for marker in ("v=", "youtu.be/", "/shorts/"):
        if marker in youtube_url:
            return youtube_url.split(marker, 1)[1].split("&", 1)[0].split("?", 1)[0].strip()
    return None


def generate_blog_post_html(
    plan: dict[str, Any],
    run_dir: Path,
    github_info: dict[str, Any],
    youtube_url: str | None = None,
) -> Path:
    """Create a viral SEO Blogger post with clickable cover image -> YouTube & code buttons -> GitHub (no raw code dump)."""
    title = html.escape(str(plan.get("video_title", "FuzzuTech Tutorial")))
    topic = html.escape(str(plan["source_topic"]["title"]))
    filename = html.escape(str(plan.get("code_filename", "main.py")))
    slug = str(plan.get("slug", "fuzzutech-project"))
    gh_url = html.escape(str(github_info.get("expected_github_url", config.GITHUB_REPO_URL)))
    raw_code_url = html.escape(f"https://raw.githubusercontent.com/fuzzutechsolution/yt/{config.GITHUB_BRANCH}/{slug}/{filename}")
    yt_target = html.escape(youtube_url or config.CHANNEL_URL)
    yt_id = _extract_youtube_id(youtube_url)
    cover_img_url = (
        f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg"
        if yt_id
        else f"https://raw.githubusercontent.com/fuzzutechsolution/yt/{config.GITHUB_BRANCH}/assets/flow_backgrounds/tech_studio_1.jpg"
    )

    bullet_items = []
    for scene in plan.get("scenes", []):
        h = html.escape(str(scene.get("headline", "")))
        n = html.escape(str(scene.get("narration", "")))
        if h:
            bullet_items.append(f"<li style='margin-bottom:8px;'><strong>{h}:</strong> {n}</li>")

    tag_pills = " ".join(
        f'<span style="display:inline-block;margin:4px 6px 4px 0;padding:4px 10px;background:#eef2ff;color:#1d4ed8;border-radius:999px;font-size:13px;font-weight:600;">#{html.escape(str(t).replace(" ", ""))}</span>'
        for t in (plan.get("tags") or [])[:8]
    )

    post_html = f"""<div style="font-family:'Segoe UI',Arial,sans-serif;line-height:1.7;color:#111827;max-width:820px;margin:0 auto;">
  <div style="text-align:center;margin-bottom:20px;">
    <a href="{yt_target}" target="_blank" rel="noopener" style="display:block;text-decoration:none;">
      <img src="{cover_img_url}" alt="{title}" style="width:100%;max-width:780px;height:auto;border-radius:14px;box-shadow:0 12px 28px rgba(2,11,31,0.28);border:2px solid #1d8aff;" />
    </a>
    <p style="font-size:13px;color:#4b5563;margin-top:8px;">&#9654;&#65039; Click the cover image above to watch the full video on <strong>YouTube ({config.CHANNEL_HANDLE})</strong></p>
  </div>

  <h2 style="color:#020b1f;font-size:26px;margin-bottom:10px;">{title}</h2>
  <p style="font-size:16px;">Aaj ke is <strong>FuzzuTech</strong> practical guide mein humne cover kiya hai: <strong>{topic}</strong>. Complete project source code GitHub repository par FREE available hai — neeche diye gaye button se direct access &amp; download karein!</p>

  <div style="display:flex;flex-wrap:wrap;gap:12px;margin:22px 0;">
    <a href="{gh_url}" target="_blank" rel="noopener" style="display:inline-block;padding:13px 22px;background:#020b1f;color:#ffd600;text-decoration:none;border-radius:10px;font-weight:bold;font-size:15px;">
      &#11015;&#65039; Download Source Code on GitHub &rarr;
    </a>
    <a href="{yt_target}" target="_blank" rel="noopener" style="display:inline-block;padding:13px 22px;background:#dc2626;color:#ffffff;text-decoration:none;border-radius:10px;font-weight:bold;font-size:15px;">
      &#9654;&#65039; Watch Full Video on YouTube
    </a>
  </div>

  <h3 style="color:#0a307a;">What You'll Learn (Step-by-Step)</h3>
  <ul style="padding-left:20px;">
    {''.join(bullet_items)}
  </ul>

  <div style="background:#f8fafc;border-left:5px solid #1d8aff;padding:16px 20px;border-radius:8px;margin:22px 0;">
    <h3 style="margin-top:0;color:#020b1f;">&#128194; Source Code &amp; Setup</h3>
    <p style="margin:6px 0;"><strong>Project Folder (GitHub):</strong> <a href="{gh_url}" target="_blank" rel="noopener">{gh_url}</a></p>
    <p style="margin:6px 0;"><strong>Direct File Link (<code>{filename}</code>):</strong> <a href="{raw_code_url}" target="_blank" rel="noopener">Open / Download {filename}</a></p>
    <p style="margin:12px 0 0 0;">
      <a href="{gh_url}" target="_blank" rel="noopener" style="display:inline-block;padding:10px 18px;background:#1d8aff;color:#ffffff;text-decoration:none;border-radius:8px;font-weight:bold;">
        Get Free Code on GitHub &rarr;
      </a>
    </p>
  </div>

  <div style="margin:18px 0;">{tag_pills}</div>

  <p style="margin-top:24px;padding-top:14px;border-top:1px solid #e5e7eb;font-size:14px;color:#374151;">
    <strong>GitHub Repo:</strong> <a href="{config.GITHUB_REPO_URL}" target="_blank" rel="noopener">{config.GITHUB_REPO_URL}</a><br/>
    <strong>Subscribe:</strong> <a href="{config.CHANNEL_URL}" target="_blank" rel="noopener">{config.CHANNEL_NAME} ({config.CHANNEL_HANDLE})</a> for Python, Flutter, AI &amp; Cybersecurity projects!
  </p>
</div>
"""
    out_path = run_dir / "blog_post.html"
    out_path.write_text(post_html, encoding="utf-8")
    return out_path


def _get_blogger_service():
    if not config.YOUTUBE_CLIENT_SECRETS.exists():
        raise FileNotFoundError(
            f"Missing OAuth file: {config.YOUTUBE_CLIENT_SECRETS}\n"
            "Enable 'Blogger API v3' in the same Google Cloud project and keep client_secrets.json here."
        )
    creds: Credentials | None = None
    if config.BLOGGER_TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(config.BLOGGER_TOKEN_FILE), BLOGGER_SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(config.YOUTUBE_CLIENT_SECRETS), BLOGGER_SCOPES)
            creds = flow.run_local_server(port=0)
        config.BLOGGER_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("blogger", "v3", credentials=creds)


def publish_to_blogger(
    plan: dict[str, Any],
    blog_html_path: Path,
    is_draft: bool = False,
) -> dict[str, Any]:
    """Publish & SCHEDULE the SEO post on Blogger Blog ID 5868977856831527686 (not draft!)."""
    blogger = _get_blogger_service()
    publish_at = (plan.get("publish_schedule") or {}).get("publish_at_utc")
    body: dict[str, Any] = {
        "kind": "blogger#post",
        "title": str(plan.get("video_title", "FuzzuTech Coding Project"))[:120],
        "content": blog_html_path.read_text(encoding="utf-8"),
        "labels": [str(t) for t in (plan.get("tags") or [])][:10],
    }
    if publish_at and not is_draft:
        body["published"] = publish_at

    res = blogger.posts().insert(blogId=config.BLOGGER_BLOG_ID, body=body, isDraft=is_draft).execute()
    return {
        "post_id": res.get("id"),
        "url": res.get("url"),
        "status": "draft" if is_draft else ("scheduled" if publish_at else "published"),
        "scheduled_for": publish_at if not is_draft else None,
        "blog_id": config.BLOGGER_BLOG_ID,
    }
