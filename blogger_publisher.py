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


def generate_blog_post_html(
    plan: dict[str, Any],
    run_dir: Path,
    github_info: dict[str, Any],
    youtube_url: str | None = None,
) -> Path:
    """Create a clean, copy-paste-ready Blogger HTML post with code & GitHub link."""
    title = html.escape(str(plan.get("video_title", "FuzzuTech Tutorial")))
    topic = html.escape(str(plan["source_topic"]["title"]))
    code = html.escape(str(plan.get("project_code", "")))
    filename = html.escape(str(plan.get("code_filename", "main.py")))
    gh_url = html.escape(str(github_info.get("expected_github_url", config.GITHUB_REPO_URL)))
    yt_block = (
        f'<p><strong>Watch Full Video:</strong> <a href="{html.escape(youtube_url)}" target="_blank">{html.escape(youtube_url)}</a></p>'
        if youtube_url
        else f'<p><strong>YouTube Channel:</strong> <a href="{config.CHANNEL_URL}" target="_blank">{config.CHANNEL_HANDLE}</a></p>'
    )

    bullet_items = []
    for scene in plan.get("scenes", []):
        h = html.escape(str(scene.get("headline", "")))
        n = html.escape(str(scene.get("narration", "")))
        if h:
            bullet_items.append(f"<li><strong>{h}:</strong> {n}</li>")

    post_html = f"""<div style="font-family:Segoe UI,Arial,sans-serif;line-height:1.65;color:#111827;">
  <h2>{title}</h2>
  <p>Aaj ke is <strong>FuzzuTech</strong> guide mein humne cover kiya hai: <strong>{topic}</strong>.</p>
  {yt_block}
  <p>
    <a href="{gh_url}" target="_blank" style="display:inline-block;padding:10px 18px;background:#0f172a;color:#00e5ff;text-decoration:none;border-radius:8px;font-weight:bold;">
      Download Source Code on GitHub &rarr;
    </a>
  </p>
  <h3>Step-by-Step Summary</h3>
  <ul>
    {''.join(bullet_items)}
  </ul>
  <h3>Complete Source Code (<code>{filename}</code>)</h3>
  <pre style="background:#0b1224;color:#e2e8f0;padding:16px;border-radius:10px;overflow-x:auto;font-family:Consolas,monospace;font-size:14px;"><code>{code}</code></pre>
  <p style="margin-top:20px;">
    <strong>GitHub Repo:</strong> <a href="{config.GITHUB_REPO_URL}" target="_blank">{config.GITHUB_REPO_URL}</a><br/>
    <strong>Subscribe:</strong> <a href="{config.CHANNEL_URL}" target="_blank">{config.CHANNEL_NAME} ({config.CHANNEL_HANDLE})</a>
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
    is_draft: bool = True,
) -> dict[str, Any]:
    """Publish or draft the HTML post on Blogger Blog ID 5868977856831527686."""
    blogger = _get_blogger_service()
    body = {
        "kind": "blogger#post",
        "title": str(plan.get("video_title", "FuzzuTech Coding Project"))[:120],
        "content": blog_html_path.read_text(encoding="utf-8"),
        "labels": [str(t) for t in (plan.get("tags") or [])][:10],
    }
    res = blogger.posts().insert(blogId=config.BLOGGER_BLOG_ID, body=body, isDraft=is_draft).execute()
    return {
        "post_id": res.get("id"),
        "url": res.get("url"),
        "status": "draft" if is_draft else "published",
        "blog_id": config.BLOGGER_BLOG_ID,
    }
