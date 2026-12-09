"""Spark GPU — headless multi-account Google Colab MCP server.

Bridges a coding agent (OpenCode, Claude Code, Cursor, ...) to Google Colab's
free/paid GPUs. Each Google account is an isolated profile (own token + own
sessions), so heavy jobs can run across accounts without stopping anything.

Run (after `uv tool install google-colab-cli`):

    python spark_gpu_mcp.py

Register in OpenCode `~/.config/opencode/opencode.json`:

    {
      "mcp": {
        "servers": {
          "spark-gpu": {
            "type": "local",
            "command": ["python", "spark_gpu_mcp.py"],
            "protocol": "legacy"
          }
        }
      }
    }

Protocol: MCP over stdio, JSON-RPC 2.0, newline-delimited.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_DIR = os.path.join(
    os.path.expanduser("~/.config/colab-cli/accounts")
)
REMOTE_REDIRECT_URI = "https://sdk.cloud.google.com/applicationdefaultauthcode.html"
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/colaboratory",
    "https://www.googleapis.com/auth/drive.file",
]
CLIENT_CONFIG = os.path.join(BASE_DIR, "oauth_config.json")

_PENDING_FLOWS: dict[str, dict] = {}


# --------------------------------------------------------------------------
# Colab CLI resolution (cross-platform)
# --------------------------------------------------------------------------
def resolve_colab_cmd() -> list[str]:
    """Return the command that runs google-colab-cli.

    Prefers the `colab` executable on PATH; falls back to
    `python -m colab_cli.cli` in the current interpreter.
    """
    exe = shutil.which("colab")
    if exe:
        return [exe]
    return [sys.executable, "-u", "-m", "colab_cli.cli"]


# --------------------------------------------------------------------------
# Profile helpers
# --------------------------------------------------------------------------
def profile_dir(name: str) -> str:
    return os.path.join(ACCOUNTS_DIR, name)


def profile_sessions_path(name: str) -> str:
    return os.path.join(profile_dir(name), "sessions.json")


def list_profiles() -> list[dict]:
    out = []
    if not os.path.isdir(ACCOUNTS_DIR):
        return out
    for entry in sorted(os.listdir(ACCOUNTS_DIR)):
        d = os.path.join(ACCOUNTS_DIR, entry)
        if not os.path.isdir(d):
            continue
        has_token = os.path.exists(os.path.join(d, "token.json"))
        n_sessions = 0
        sp = os.path.join(d, "sessions.json")
        if os.path.exists(sp):
            try:
                data = json.load(open(sp, encoding="utf-8"))
                n_sessions = len(data) if isinstance(data, dict) else 0
            except Exception:
                n_sessions = 0
        out.append({"account": entry, "authenticated": has_token,
                    "sessions": n_sessions})
    return out


def colab_env(account: str) -> dict:
    env = dict(os.environ)
    env.pop("PYTHON_KEYRING_BACKEND", None)
    env["PYTHON_KEYRING_BACKEND"] = "spark_gpu_keyring.FileKeyring"
    env["COLAB_PROFILE_DIR"] = profile_dir(account)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def run_colab(account: str, args: list[str], timeout: int = 120,
              stdin_data: str | None = None) -> dict:
    cmd = resolve_colab_cmd() + ["--config", profile_sessions_path(account)] + args
    try:
        proc = subprocess.run(
            cmd, input=stdin_data, capture_output=True, text=True,
            timeout=timeout, env=colab_env(account),
            encoding="utf-8", errors="replace",
        )
        return {
            "exit": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "ok": proc.returncode == 0,
        }
    except subprocess.TimeoutExpired as exc:
        return {"exit": -1, "stdout": exc.stdout or "",
                "stderr": exc.stderr or "", "ok": False, "error": "timeout"}
    except Exception as exc:
        return {"exit": -1, "stdout": "", "stderr": "", "ok": False,
                "error": str(exc)}


# --------------------------------------------------------------------------
# OAuth login
# --------------------------------------------------------------------------
def begin_login(account: str) -> str:
    from google_auth_oauthlib.flow import InstalledAppFlow
    if account in _PENDING_FLOWS:
        return _PENDING_FLOWS[account]["url"]
    if not os.path.exists(CLIENT_CONFIG):
        raise FileNotFoundError(
            "oauth_config.json missing (install google-colab-cli or copy the "
            "file from the package)"
        )
    client_config = json.load(open(CLIENT_CONFIG, encoding="utf-8"))
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    flow.redirect_uri = REMOTE_REDIRECT_URI
    auth_url, _ = flow.authorization_url(prompt="consent", token_usage="remote")
    _PENDING_FLOWS[account] = {"flow": flow, "url": auth_url, "created": time.time()}
    return auth_url


def finish_login(account: str, code: str) -> dict:
    pending = _PENDING_FLOWS.pop(account, None)
    if not pending:
        return {"ok": False, "error": "No pending login. Call account_begin_login first."}
    flow = pending["flow"]
    flow.oauth2session.scope = None
    try:
        token = flow.fetch_token(code=code)
    except Exception as exc:
        return {"ok": False, "error": f"Token exchange failed: {exc}"}
    flow.oauth2session.scope = token.get("scope")
    os.makedirs(profile_dir(account), exist_ok=True)
    token_path = os.path.join(profile_dir(account), "token.json")
    with open(token_path, "w", encoding="utf-8") as fh:
        json.dump({"service": "google-colab-cli", "username": "oauth_token",
                   "value": flow.credentials.to_json()}, fh)
    try:
        os.chmod(token_path, 0o600)
    except Exception:
        pass
    return {"ok": True, "account": account}


# --------------------------------------------------------------------------
# MCP plumbing
# --------------------------------------------------------------------------
TOOLS = [
    {"name": "account_begin_login",
     "description": "Start Google sign-in for a (new) Colab account profile. "
                    "Returns the OAuth URL you must open in a browser, approve, "
                    "and paste the resulting authorization code back via "
                    "account_finish_login.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"}},
                     "required": ["account"]}},
    {"name": "account_finish_login",
     "description": "Complete sign-in for an account profile with the "
                    "authorization code from Google's landing page.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "code": {"type": "string"}},
                     "required": ["account", "code"]}},
    {"name": "account_list",
     "description": "List all Colab account profiles with auth status and "
                    "session counts.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "account_remove",
     "description": "Delete an account profile (token + sessions metadata). "
                    "Running remote VMs keep working until stopped; your "
                    "access to them is removed with the profile.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"}},
                     "required": ["account"]}},
    {"name": "session_new",
     "description": "Provision a fresh Colab runtime on an account. Use "
                    "gpu='T4' (free tier), or 'A100'/'L4' with paid plans.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "name": {"type": "string"},
                                    "gpu": {"type": "string"},
                                    "high_mem": {"type": "boolean"}},
                     "required": ["account"]}},
    {"name": "session_list",
     "description": "List sessions of an account.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"}},
                     "required": ["account"]}},
    {"name": "session_status",
     "description": "Show hardware/status of one session.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"}},
                     "required": ["account", "session"]}},
    {"name": "session_stop",
     "description": "Terminate a session and release its GPU resources.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"}},
                     "required": ["account", "session"]}},
    {"name": "session_exec",
     "description": "Execute Python code (or a local file via 'file') on a "
                    "session. Returns cell output.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"},
                                    "code": {"type": "string"},
                                    "file": {"type": "string"},
                                    "timeout": {"type": "integer"}},
                     "required": ["account", "session"]}},
    {"name": "session_install",
     "description": "Install packages on a session (uv, falls back to pip).",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"},
                                    "packages": {"type": "array",
                                                 "items": {"type": "string"}}},
                     "required": ["account", "session", "packages"]}},
    {"name": "file_upload",
     "description": "Upload a local file to the session VM.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"},
                                    "local": {"type": "string"},
                                    "remote": {"type": "string"}},
                     "required": ["account", "session", "local", "remote"]}},
    {"name": "file_download",
     "description": "Download a remote file from the session VM locally.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"},
                                    "remote": {"type": "string"},
                                    "local": {"type": "string"}},
                     "required": ["account", "session", "remote", "local"]}},
    {"name": "file_list",
     "description": "List remote files on the VM.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"},
                                    "session": {"type": "string"},
                                    "path": {"type": "string"}},
                     "required": ["account", "session"]}},
    {"name": "usage",
     "description": "Show compute-unit balance for an account.",
     "inputSchema": {"type": "object",
                     "properties": {"account": {"type": "string"}},
                     "required": ["account"]}},
    {"name": "sessions_all",
     "description": "Sessions across ALL accounts at a glance.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def handle_call(name: str, args: dict) -> dict:
    try:
        if name == "account_begin_login":
            account = str(args["account"])
            url = begin_login(account)
            return {"ok": True, "account": account, "url": url,
                    "instructions": "Open this URL in a browser, sign in, "
                                    "approve, and send the authorization code "
                                    "to account_finish_login."}
        if name == "account_finish_login":
            return finish_login(str(args["account"]), str(args["code"]))
        if name == "account_list":
            return {"ok": True, "accounts": list_profiles()}
        if name == "account_remove":
            account = str(args["account"])
            import shutil as _shutil
            d = profile_dir(account)
            if os.path.isdir(d):
                _shutil.rmtree(d, ignore_errors=True)
            return {"ok": True, "account": account}
        if name == "session_new":
            account = str(args["account"])
            cmd = ["new"]
            if args.get("name"):
                cmd += ["-s", str(args["name"])]
            if args.get("gpu"):
                cmd += ["--gpu", str(args["gpu"])]
            if args.get("high_mem"):
                cmd += ["--high-mem"]
            r = run_colab(account, cmd, timeout=240)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "session_list":
            r = run_colab(str(args["account"]), ["sessions"], timeout=120)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "session_status":
            r = run_colab(str(args["account"]),
                          ["status", "-s", str(args["session"])], timeout=120)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "session_stop":
            r = run_colab(str(args["account"]),
                          ["stop", "-s", str(args["session"])], timeout=180)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "session_exec":
            account = str(args["account"])
            session = str(args["session"])
            timeout = int(args.get("timeout") or 600)
            if args.get("code"):
                code = str(args["code"])
                r = run_colab(account, ["exec", "-s", session],
                              timeout=timeout, stdin_data=code)
            elif args.get("file"):
                fpath = str(args["file"])
                dirname = os.path.dirname(os.path.abspath(fpath))
                r = run_colab(account, ["exec", "-s", session, "-f", fpath],
                              timeout=timeout, cwd=dirname)
            else:
                return {"ok": False, "error": "Provide 'code' or 'file'."}
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "session_install":
            account = str(args["account"])
            session = str(args["session"])
            pkgs = [str(p) for p in args.get("packages", [])]
            if not pkgs:
                return {"ok": False, "error": "packages required"}
            r = run_colab(account, ["install", "-s", session] + pkgs,
                          timeout=600)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "file_upload":
            r = run_colab(str(args["account"]),
                          ["upload", "-s", str(args["session"]),
                           str(args["local"]), str(args["remote"])],
                          timeout=300)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "file_download":
            r = run_colab(str(args["account"]),
                          ["download", "-s", str(args["session"]),
                           str(args["remote"]), str(args["local"])],
                          timeout=300)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "file_list":
            cmd = ["ls", "-s", str(args["session"])]
            if args.get("path"):
                cmd.append(str(args["path"]))
            r = run_colab(str(args["account"]), cmd, timeout=120)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "usage":
            r = run_colab(str(args["account"]), ["usage"], timeout=120)
            return {"ok": r["ok"], "exit": r["exit"], "stdout": r["stdout"],
                    "stderr": r["stderr"]}
        if name == "sessions_all":
            result = {}
            for prof in list_profiles():
                acc = prof["account"]
                r = run_colab(acc, ["sessions"], timeout=120)
                result[acc] = {"authenticated": prof["authenticated"],
                               "output": r["stdout"] or r["stderr"],
                               "ok": r["ok"]}
            return {"ok": True, "sessions": result}
        return {"ok": False, "error": f"Unknown tool: {name}"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def send(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        if method == "initialize":
            send({"jsonrpc": "2.0", "id": req_id,
                  "result": {"protocolVersion": "2024-11-05",
                             "capabilities": {"tools": {"listChanged": False}},
                             "serverInfo": {"name": "spark-gpu",
                                            "version": "1.0.0"}}})
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": req_id,
                  "result": {"tools": TOOLS}})
        elif method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments") or {}
            result = handle_call(name, args)
            text = json.dumps(result, ensure_ascii=False, indent=2)
            send({"jsonrpc": "2.0", "id": req_id,
                  "result": {"content": [{"type": "text", "text": text}],
                             "isError": not result.get("ok", True)}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": req_id,
                  "error": {"code": -32601, "message": f"Method not found: {method}"}})


if __name__ == "__main__":
    main()
