"""Spark GPU — persistent login helper for one account profile.

Standalone daemon: prints the OAuth URL, polls a code file, exchanges the
code, and writes the profile token.json. Avoids MCP process-lifetime issues.

Usage: python spark_gpu_login_helper.py <account> <workdir>
Files in workdir: login_url.txt (out), login_code.txt (in), login_result.txt (out)
"""
from __future__ import annotations

import json
import os
import sys
import time

WORKDIR = sys.argv[2] if len(sys.argv) > 2 else os.getcwd()
ACCOUNT = sys.argv[1]
URL_FILE = os.path.join(WORKDIR, "login_url.txt")
CODE_FILE = os.path.join(WORKDIR, "login_code.txt")
RESULT_FILE = os.path.join(WORKDIR, "login_result.txt")

PROFILE_DIR = os.path.join(
    os.path.expanduser("~/.config/colab-cli/accounts"), ACCOUNT
)
TOKEN_PATH = os.path.join(PROFILE_DIR, "token.json")
REMOTE_REDIRECT_URI = "https://sdk.cloud.google.com/applicationdefaultauthcode.html"
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/colaboratory",
    "https://www.googleapis.com/auth/drive.file",
]


def client_config() -> dict:
    cands = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "oauth_config.json"),
        os.path.join(
            os.path.expanduser("~"),
            "AppData", "Roaming", "uv", "tools", "google-colab-cli",
            "Lib", "site-packages", "colab_cli", "oauth_config.json",
        ),
    ]
    for p in cands:
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise FileNotFoundError("OAuth client config not found")


def main() -> int:
    from google_auth_oauthlib.flow import InstalledAppFlow

    for f in (URL_FILE, CODE_FILE, RESULT_FILE):
        try:
            os.remove(f)
        except FileNotFoundError:
            pass

    flow = InstalledAppFlow.from_client_config(client_config(), SCOPES)
    flow.redirect_uri = REMOTE_REDIRECT_URI
    auth_url, _ = flow.authorization_url(prompt="consent", token_usage="remote")
    with open(URL_FILE, "w", encoding="utf-8") as fh:
        fh.write(auth_url)

    deadline = time.time() + 30 * 60
    code = None
    while time.time() < deadline:
        if os.path.exists(CODE_FILE):
            raw = open(CODE_FILE, encoding="utf-8").read().strip()
            if raw:
                code = raw
                break
        time.sleep(1.5)
    if not code:
        with open(RESULT_FILE, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ok": False, "error": "timeout waiting for code"}))
        return 1

    flow.oauth2session.scope = None
    try:
        token = flow.fetch_token(code=code)
    except Exception as exc:
        with open(RESULT_FILE, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ok": False, "error": f"token exchange failed: {exc}"}))
        return 1
    flow.oauth2session.scope = token.get("scope")

    os.makedirs(PROFILE_DIR, exist_ok=True)
    with open(TOKEN_PATH, "w", encoding="utf-8") as fh:
        json.dump({"service": "google-colab-cli", "username": "oauth_token",
                   "value": flow.credentials.to_json()}, fh)
    try:
        os.chmod(TOKEN_PATH, 0o600)
    except Exception:
        pass

    with open(RESULT_FILE, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ok": True, "account": ACCOUNT}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
