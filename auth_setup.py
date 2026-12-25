"""One-time Google OAuth setup for BOTH YouTube Upload & Blogger Auto-Post.

Run this once locally:
    python auth_setup.py

It opens your browser twice (YouTube, then Blogger) and saves:
  - youtube_token.json
  - blogger_token.json

Copy those JSON contents into GitHub Actions Secrets so the cloud workflow
runs 24x7 even when your laptop is OFF!
"""

from __future__ import annotations

from google_auth_oauthlib.flow import InstalledAppFlow

import config

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]
BLOGGER_SCOPES = [
    "https://www.googleapis.com/auth/blogger",
]


def authorize(label: str, scopes: list[str], out_file):
    if not config.YOUTUBE_CLIENT_SECRETS.exists():
        raise FileNotFoundError(f"Missing {config.YOUTUBE_CLIENT_SECRETS}")
    print(f"\n[{label}] Opening browser to authorize your @fuzzutech Google account...")
    flow = InstalledAppFlow.from_client_secrets_file(str(config.YOUTUBE_CLIENT_SECRETS), scopes)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    out_file.write_text(creds.to_json(), encoding="utf-8")
    print(f"[{label}] SUCCESS! Token saved to: {out_file}")


def main() -> None:
    authorize("YouTube Data API v3", YOUTUBE_SCOPES, config.YOUTUBE_TOKEN_FILE)
    authorize("Blogger API v3", BLOGGER_SCOPES, config.BLOGGER_TOKEN_FILE)
    print("\nALL DONE! Both youtube_token.json and blogger_token.json are ready.")
    print("Next: paste their contents into GitHub Secrets for 24x7 Laptop-OFF automation!")


if __name__ == "__main__":
    main()
