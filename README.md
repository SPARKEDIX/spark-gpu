<div align="center">

# ⚡ Spark GPU

**Headless multi-account Google Colab GPU access — for any coding agent.**

Turn your free Google Colab GPUs (Tesla T4) into a private compute cluster.
One MCP server, many accounts, zero browsers — jobs keep running while the
monitor auto-failovers across accounts.

```
⚡ 15 tools · MIT Licensed · Python 3.10+ · OpenCode / Claude Code / Cursor
```

</div>

---

## What it does

| | |
|---|---|
| 🖥️ **Headless** | Provision GPUs & run training from your terminal/agent. Browser needed only once per account (login). |
| 👥 **Multi-account** | Each Google account = isolated profile (own token + own sessions). Add unlimited accounts. |
| 🔁 **Auto-failover** | Background monitor detects quota/limit/session death and switches the job to the next healthy account — without touching other running work. |
| 🔐 **Token-safe** | Tokens stay in your local `~/.config/colab-cli/accounts/<name>/token.json` (600 perms). Nothing is ever uploaded or shared. |

## Quick start

```bash
# 1. Install Google's Colab CLI (one time)
uv tool install google-colab-cli

# 2. Run the MCP server
python spark_gpu_mcp.py
```

### Register in OpenCode (`~/.config/opencode/opencode.json`)

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "spark-gpu": {
        "type": "local",
        "command": ["python", "/abs/path/to/spark_gpu_mcp.py"],
        "protocol": "legacy"
      }
    }
  }
}
```

> `"protocol": "legacy"` is required — this server speaks classic MCP.

## First run

```
1. Agent: call  account_begin_login  (account: "main")
2. You  : open the returned URL → sign in → approve
3. Agent: call  account_finish_login  (code: "…")
4. Done  → call session_new --gpu T4 → session_exec → train 🚀
```

## Tools

**Accounts**
| Tool | Purpose |
|---|---|
| `account_begin_login` | Start sign-in → returns OAuth URL |
| `account_finish_login` | Submit authorization code to finish login |
| `account_list` | Profiles + auth status + session counts |
| `account_remove` | Delete a profile |

**Sessions**
| Tool | Purpose |
|---|---|
| `session_new` | Provision runtime (`--gpu T4 / A100 / L4`) |
| `session_list` / `session_status` | List / inspect |
| `session_exec` | Run code (or a local file) on the VM |
| `session_install` | Install packages (uv/pip) |
| `session_stop` | Terminate + free GPU |

**Files & info**
| Tool | Purpose |
|---|---|
| `file_upload` / `file_download` / `file_list` | Move files |
| `usage` | Compute-unit balance |
| `sessions_all` | All accounts at a glance |

## Monitor (auto-failover)

```bash
python spark_gpu_monitor.py --job mytrain --script train.py --gpu T4 --interval 60
python spark_gpu_monitor.py --status          # live state
# stop → write {"action":"stop"} to monitor_ctl.json
```

- Probes every account via `usage`; marks limited accounts on quota errors, terminated sessions, or (optional) low paid balance (`--min-balance 10`)
- On failure: creates a fresh session on the next healthy account and re-runs the job
- **Tip:** make your script checkpoint (`torch.save`) and accept `--resume` — failover then resumes, not restarts

## Anti-abuse note 🛡️

Google disallows *using multiple free accounts to bypass usage/limits*. Use
this for legitimate multi-account setups (separate real accounts, family,
paid plans). Abusing free tier risks **account bans** — don't farm the free
pool. Free T4 sessions have ~12 h max runtime and unpublished weekly quotas.

## License

[MIT](LICENSE) — made with ⚡ by SPARKEDIX.

---
*Not affiliated with Google. Uses the official `google-colab-cli` under the hood.*
