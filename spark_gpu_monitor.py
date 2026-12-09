"""spark_gpu_monitor.py — background GPU-limit monitor + auto-failover.

Watches all Colab account profiles in ~/.config/colab-cli/accounts. When a
job's session dies, or an account fails to provision (quota/limit), the monitor
switches the job to the next healthy account WITHOUT touching other running work.

Features:
  - Jobs: {id, script, gpu, session, account} defined via CLI args.
  - Health probes: cheap `usage` calls; optional paid-balance guard.
  - Failover triggers:
      * `session_new` returns quota/limit/error -> account marked limited + backoff
      * a job session no longer exists on the server -> moved to next account
      * exec returns quota/terminated patterns -> session considered dead
      * paid balance below --min-balance -> account marked limited (balance < X)
  - State: monitor.json | Log: monitor.log | Stop: monitor_ctl.json
    {"action":"stop"} in the same directory as this file.

Usage:
  python spark_gpu_monitor.py --job gpu01 --script train.py [--gpu T4] [--interval 60] [--min-balance 0]
  python spark_gpu_monitor.py --status
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import uuid

MONDIR = os.path.dirname(os.path.abspath(__file__))
ACC_DIR = os.path.join(os.path.expanduser("~/.config/colab-cli/accounts"))
STATE = os.path.join(MONDIR, "monitor.json")
CTL = os.path.join(MONDIR, "monitor_ctl.json")
LOG_PATH = os.path.join(MONDIR, "monitor.log")
LIMIT_PATTERNS = ("quota", "limit", "exhaust", "no free", "insufficient",
                  "terminated", "not found", "deadline", "too many")
BACKOFF_SECONDS = 900

DEFAULT_INTERVAL = 60
DEFAULT_GPU = "T4"
DEFAULT_MIN_BALANCE = 0.0  # 0 = disabled (free tier shows 0.00 balance always)


def colab_cmd() -> list[str]:
    exe = shutil.which("colab")
    if exe:
        return [exe]
    return [sys.executable, "-u", "-m", "colab_cli.cli"]


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str) -> None:
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def profiles() -> list[str]:
    if not os.path.isdir(ACC_DIR):
        return []
    return sorted(
        e for e in os.listdir(ACC_DIR)
        if os.path.isdir(os.path.join(ACC_DIR, e))
        and os.path.exists(os.path.join(ACC_DIR, e, "token.json"))
    )


def env_for(account: str) -> dict:
    env = dict(os.environ)
    env["PYTHON_KEYRING_BACKEND"] = "spark_gpu_keyring.FileKeyring"
    env["COLAB_PROFILE_DIR"] = os.path.join(ACC_DIR, account)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def run_colab(account: str, args: list[str], timeout: int = 120,
              stdin_data: str | None = None) -> dict:
    cmd = colab_cmd() + ["--config",
                         os.path.join(ACC_DIR, account, "sessions.json")] + args
    try:
        p = subprocess.run(cmd, input=stdin_data, capture_output=True, text=True,
                           timeout=timeout, env=env_for(account),
                           encoding="utf-8", errors="replace")
        return {"exit": p.returncode, "out": p.stdout or "",
                "err": p.stderr or "", "ok": p.returncode == 0}
    except subprocess.TimeoutExpired as e:
        return {"exit": -1, "out": e.stdout or "", "err": e.stderr or "",
                "ok": False, "reason": "timeout"}
    except Exception as exc:
        return {"exit": -1, "out": "", "err": str(exc), "ok": False,
                "reason": "exception"}


def account_limited(account: str, min_balance: float) -> tuple[bool, str]:
    r = run_colab(account, ["usage"], timeout=60)
    if not r["ok"]:
        text = (r["out"] + r["err"]).lower()
        for pat in LIMIT_PATTERNS:
            if pat in text:
                return True, f"usage probe: {pat}"
        return False, ""
    text = r["out"]
    if min_balance > 0:
        try:
            for line in text.splitlines():
                if "balance" in line.lower():
                    val = line.split(":", 1)[1].strip().split()[0]
                    bal = float(val)
                    if bal < min_balance:
                        return True, f"balance {bal} < {min_balance}"
                    break
        except Exception:
            pass
    return False, ""


def session_exists(account: str, session: str) -> bool:
    r = run_colab(account, ["sessions"], timeout=90)
    return session in (r["out"] + r["err"])


def create_session(account: str, gpu: str, session: str) -> dict:
    args = ["new", "-s", session]
    if gpu:
        args += ["--gpu", gpu]
    return run_colab(account, args, timeout=240)


def load_state() -> dict:
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding="utf-8"))
        except Exception:
            pass
    return {"accounts": {}, "jobs": {}, "created": now()}


def save_state(state: dict) -> None:
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)


def stop_requested() -> bool:
    if os.path.exists(CTL):
        try:
            ctl = json.load(open(CTL, encoding="utf-8"))
            return ctl.get("action") == "stop"
        except Exception:
            pass
    return False


def run_job_loop(job: dict, interval: int, min_balance: float) -> None:
    job_id = job["id"]
    script = os.path.abspath(job["script"])
    gpu = job.get("gpu") or DEFAULT_GPU
    session_name = job.get("session") or f"{job_id}-run"
    state = load_state()
    state.setdefault("accounts", {})
    state.setdefault("jobs", {})
    state["jobs"][job_id] = state["jobs"].get(job_id, {})
    jstate = state["jobs"][job_id]
    jstate.update({"script": script, "gpu": gpu, "status": "running",
                   "since": jstate.get("since", now())})
    save_state(state)
    log(f"monitor started: job={job_id} script={script} gpu={gpu} interval={interval}s")

    current_account = jstate.get("account")

    while True:
        if stop_requested():
            jstate["status"] = "stopped"
            save_state(state)
            log("stop requested; monitor exiting")
            break

        accounts = profiles()
        if not accounts:
            log("no authenticated accounts; sleeping")
            time.sleep(interval)
            continue

        for acc in accounts:
            h = state["accounts"].setdefault(acc, {})
            if h.get("backoff_until") and time.time() < h["backoff_until"]:
                continue
            limited, why = account_limited(acc, min_balance)
            if limited:
                h["status"] = "limited"
                h["reason"] = why
                h["backoff_until"] = time.time() + BACKOFF_SECONDS
                log(f"account '{acc}' limited ({why}); backoff {BACKOFF_SECONDS}s")
            else:
                h["status"] = "ok"
                h.pop("reason", None)
                h.pop("backoff_until", None)

        healthy_accounts = [a for a in accounts
                            if state["accounts"].get(a, {}).get("status") != "limited"]
        if not healthy_accounts:
            log("no healthy account right now; sleeping")
            jstate["status"] = "waiting_healthy_account"
            save_state(state)
            time.sleep(interval)
            continue

        if current_account not in healthy_accounts:
            old = current_account
            current_account = min(healthy_accounts)
            log(f"switching job {job_id}: {old} -> {current_account}")
            jstate["account"] = current_account
            jstate["switches"] = jstate.get("switches", 0) + 1
            save_state(state)

        if not session_exists(current_account, session_name):
            log(f"creating session '{session_name}' on '{current_account}'")
            r = create_session(current_account, gpu, session_name)
            if not r["ok"]:
                text = (r["out"] + r["err"]).lower()
                limited = any(p in text for p in LIMIT_PATTERNS)
                if limited:
                    state["accounts"].setdefault(current_account, {})["status"] = "limited"
                    state["accounts"][current_account]["reason"] = "session creation quota"
                    state["accounts"][current_account]["backoff_until"] = (
                        time.time() + BACKOFF_SECONDS)
                    log(f"session creation on '{current_account}' hit limit -> backoff")
                    current_account = None
                    save_state(state)
                    time.sleep(interval)
                    continue
                log(f"session creation failed on '{current_account}': {text[:200]}")
                time.sleep(interval)
                continue
            log(f"session '{session_name}' ready on '{current_account}' "
                f"({r['out'].strip()[-80:]})")

        jstate["status"] = "running"
        jstate["last_run_at"] = now()
        save_state(state)
        log(f"executing {script} on '{current_account}'/'{session_name}'")
        cmd = colab_cmd() + ["--config",
                             os.path.join(ACC_DIR, current_account, "sessions.json"),
                             "exec", "-s", session_name, "-f", script]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=60 * 60, env=env_for(current_account),
                               encoding="utf-8", errors="replace")
            outp = (p.stdout or "") + (p.stderr or "")
        except subprocess.TimeoutExpired as e:
            outp = (e.stdout or "") + (e.stderr or "")
            p = None
        text = outp.lower()

        ok = (p is not None and p.returncode == 0 and not any(
            pat in text for pat in LIMIT_PATTERNS))
        if ok:
            log(f"job {job_id} finished successfully on '{current_account}'")
            jstate["status"] = "finished"
            jstate["finished_account"] = current_account
            jstate["finished_at"] = now()
            save_state(state)
            break

        reason = "exec error"
        for pat in LIMIT_PATTERNS:
            if pat in text:
                reason = f"limit pattern: {pat}"
                break
        log(f"job run failed ({reason}); will fail over on '{current_account}'")
        state["accounts"].setdefault(current_account, {})["status"] = "limited"
        state["accounts"][current_account]["reason"] = f"exec: {reason}"
        state["accounts"][current_account]["backoff_until"] = (
            time.time() + BACKOFF_SECONDS)
        current_account = None
        jstate["account"] = None
        jstate["last_error"] = reason
        save_state(state)
        time.sleep(interval)


def print_status() -> None:
    if not os.path.exists(STATE):
        print(json.dumps({"running": False}, indent=2))
        return
    state = load_state()
    state["running"] = not stop_requested()
    print(json.dumps(state, indent=2, ensure_ascii=False))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", help="job id (default: auto)")
    ap.add_argument("--script", help="path to python script to run on GPU")
    ap.add_argument("--gpu", default=DEFAULT_GPU)
    ap.add_argument("--interval", type=int, default=DEFAULT_INTERVAL)
    ap.add_argument("--min-balance", type=float, default=DEFAULT_MIN_BALANCE)
    ap.add_argument("--status", action="store_true", help="print status and exit")
    args = ap.parse_args()

    if args.status:
        print_status()
        return 0
    if not args.script:
        print("--script required unless --status")
        return 2
    job = {
        "id": args.job or f"job-{uuid.uuid4().hex[:8]}",
        "script": args.script,
        "gpu": args.gpu,
    }
    run_job_loop(job, args.interval, args.min_balance)
    return 0


if __name__ == "__main__":
    sys.exit(main())
