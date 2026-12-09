"""Spark GPU — headless multi-account Google Colab MCP server (self-bootstrapping).

⚡ ZERO-SETUP: the server installs its own private runtime (google-colab-cli
   + google-auth-oauthlib) into an isolated venv on first run. Users never
   touch a terminal for setup — they only run this file (or the launchers).

Agent-agnostic: standard MCP over stdio (JSON-RPC 2.0, newline-delimited).
Works with OpenCode, Claude Code, Cursor, Gemini CLI, any MCP client.

Usage:
    python spark_gpu_mcp.py

Register with your client, e.g. OpenCode (~/.config/opencode/opencode.json):
    {
      "mcp": { "servers": {
        "spark-gpu": {
          "type": "local",
          "command": ["python", "/abs/path/to/spark_gpu_mcp.py"],
          "protocol": "legacy"
        }
      } }
    }
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_DIR = os.path.join(os.path.expanduser("~/.config/colab-cli/accounts"))
SPARK_DIR = os.path.join(
    os.path.expanduser("~/.config/opencode/spark-gpu")
)
RUNTIME_DIR = os.environ.get(
    "SPARK_GPU_RUNTIME_DIR",
    os.path.join(SPARK_DIR, "runtime"),
)
WORKDIR = os.path.join(SPARK_DIR, "work")
REMOTE_REDIRECT_URI = "https://sdk.cloud.google.com/applicationdefaultauthcode.html"
CLIENT_CONFIG = os.path.join(BASE_DIR, "oauth_config.json")
MAX_RUNTIME_WAIT = 240  # seconds for first-time auto-install

_PENDING_LOGINS: dict[str, dict] = {}


# --------------------------------------------------------------------------
# Runtime bootstrap (auto-install google-colab-cli)
# --------------------------------------------------------------------------
def _venv_python() -> str:
    if sys.platform == "win32":
        return os.path.join(RUNTIME_DIR, "venv", "Scripts", "python.exe")
    return os.path.join(RUNTIME_DIR, "venv", "bin", "python")


def runtime_ready() -> bool:
    py = _venv_python()
    if not os.path.exists(py):
        return False
    base = os.path.dirname(os.path.dirname(py))  # venv root
    if sys.platform == "win32":
        sp = os.path.join(base, "Lib", "site-packages")
    else:
        candidates = glob.glob(os.path.join(base, "lib", "python*", "site-packages"))
        sp = candidates[0] if candidates else os.path.join(base, "lib", "site-packages")
    return os.path.exists(os.path.join(sp, "spark_gpu_keyring.py"))


def ensure_runtime(progress: bool = True) -> str:
    """Create the private venv + install deps if missing. Returns venv python."""
    py = _venv_python()
    if os.path.exists(py):
        return py

    os.makedirs(RUNTIME_DIR, exist_ok=True)
    uv = shutil.which("uv")
    try:
        if uv:
            subprocess.run([uv, "venv", os.path.join(RUNTIME_DIR, "venv")],
                           check=True, timeout=120,
                           capture_output=True, text=True)
            subprocess.run(
                [uv, "pip", "install", "--python", py,
                 "google-colab-cli", "google-auth-oauthlib"],
                check=True, timeout=MAX_RUNTIME_WAIT,
                capture_output=True, text=True,
            )
        else:
            base_py = shutil.which("python") or sys.executable
            subprocess.run([base_py, "-m", "venv", os.path.join(RUNTIME_DIR, "venv")],
                           check=True, timeout=120,
                           capture_output=True, text=True)
            subprocess.run(
                [py, "-m", "pip", "install", "--quiet",
                 "google-colab-cli", "google-auth-oauthlib"],
                check=True, timeout=MAX_RUNTIME_WAIT,
                capture_output=True, text=True,
            )
        # install the per-profile keyring backend into the runtime venv
        sp = os.path.join(RUNTIME_DIR, "venv", "Lib", "site-packages") \
            if sys.platform == "win32" else os.path.join(
                RUNTIME_DIR, "venv", "lib", "site-packages")
        os.makedirs(sp, exist_ok=True)
        shutil.copy2(
            os.path.join(BASE_DIR, "spark_gpu_keyring.py"),
            os.path.join(sp, "spark_gpu_keyring.py"),
        )
        return py
    except Exception as exc:
        raise RuntimeError(
            f"Auto-bootstrap failed ({exc}). Install manually: "
            "`uv tool install google-colab-cli`."
        ) from exc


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


def colab_env(account: str, py: str) -> dict:
    env = dict(os.environ)
    env.pop("PYTHON_KEYRING_BACKEND", None)
    env["PYTHON_KEYRING_BACKEND"] = "spark_gpu_keyring.FileKeyring"
    env["COLAB_PROFILE_DIR"] = profile_dir(account)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def run_colab(account: str, args: list[str], timeout: int = 120,
              stdin_data: str | None = None, py: str | None = None) -> dict:
    py = py or _venv_python()
    cmd = [py, "-u", "-m", "colab_cli.cli",
           "--config", profile_sessions_path(account)] + args
    try:
        proc = subprocess.run(
            cmd, input=stdin_data, capture_output=True, text=True,
            timeout=timeout, env=colab_env(account, py),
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
# OAuth login (via detached helper running in the runtime venv)
# --------------------------------------------------------------------------
def begin_login(account: str, py: str | None = None) -> dict:
    py = py or _venv_python()
    os.makedirs(WORKDIR, exist_ok=True)
    url_file = os.path.join(WORKDIR, f"login_url_{account}.txt")
    code_file = os.path.join(WORKDIR, f"login_code_{account}.txt")
    result_file = os.path.join(WORKDIR, f"login_result_{account}.txt")
    for f in (url_file, code_file, result_file):
        try:
            os.remove(f)
        except FileNotFoundError:
            pass

    helper = os.path.join(BASE_DIR, "spark_gpu_login_helper.py")
    proc = subprocess.Popen(
        [py, "-u", helper, account, WORKDIR],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )
    _PENDING_LOGINS[account] = {
        "url_file": url_file, "code_file": code_file,
        "result_file": result_file, "proc": proc,
    }
    # wait for URL (max 30s)
    deadline = time.time() + 30
    while time.time() < deadline:
        if os.path.exists(url_file):
            url = open(url_file, encoding="utf-8").read().strip()
            if url:
                return {"ok": True, "account": account, "url": url,
                        "instructions": "Open the URL, sign in, approve, and "
                                        "paste the authorization code via "
                                        "account_finish_login."}
        time.sleep(0.5)
    return {"ok": False, "error": "Timed out generating login URL."}


def finish_login(account: str, code: str) -> dict:
    pending = _PENDING_LOGINS.pop(account, None)
    if not pending:
        return {"ok": False, "error": "No pending login. Call account_begin_login first."}
    with open(pending["code_file"], "w", encoding="utf-8") as fh:
        fh.write(code.strip())
    deadline = time.time() + 40
    while time.time() < deadline:
        if os.path.exists(pending["result_file"]):
            data = json.load(open(pending["result_file"], encoding="utf-8"))
            return data
        time.sleep(0.5)
    return {"ok": False, "error": "Timed out waiting for login completion."}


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
    {"name": "runtime_status",
     "description": "Show the self-bootstrap runtime state (venv ready?, "
                    "installed packages, profile count).",
     "inputSchema": {"type": "object", "properties": {}}},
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
            return begin_login(account)
        if name == "account_finish_login":
            return finish_login(str(args["account"]), str(args["code"]))
        if name == "account_list":
            return {"ok": True, "accounts": list_profiles()}
        if name == "account_remove":
            account = str(args["account"])
            d = profile_dir(account)
            if os.path.isdir(d):
                shutil.rmtree(d, ignore_errors=True)
            return {"ok": True, "account": account}
        if name == "runtime_status":
            py = _venv_python()
            return {"ok": True,
                    "runtime_dir": RUNTIME_DIR,
                    "venv_ready": os.path.exists(py),
                    "profiles": list_profiles()}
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
    # bootstrapping is lazy: only happens when a tool that needs the CLI runs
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
                                            "version": "2.0.0"}}})
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": req_id,
                  "result": {"tools": TOOLS}})
        elif method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments") or {}
            # ensure runtime before anything that talks to the Colab CLI
            if name not in ("account_begin_login", "account_finish_login",
                            "account_list", "account_remove", "runtime_status"):
                try:
                    ensure_runtime()
                except Exception as exc:
                    result = {"ok": False,
                              "error": f"Runtime bootstrap failed: {exc}"}
                    text = json.dumps(result, ensure_ascii=False, indent=2)
                    send({"jsonrpc": "2.0", "id": req_id,
                          "result": {"content": [{"type": "text",
                                                  "text": text}],
                                     "isError": True}})
                    continue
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
