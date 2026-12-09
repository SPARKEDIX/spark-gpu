<div align="center">

# ⚡ Spark GPU

**Free GPU compute for ANY coding agent — Claude Code · Cursor · OpenCode · anything MCP.**

![MIT License](https://img.shields.io/badge/license-MIT-0d1117?style=flat-square&labelColor=f5a623)
![Python](https://img.shields.io/badge/python-3.10%2B-0d1117?style=flat-square&labelColor=f5a623)
![Platform](https://img.shields.io/badge/platform-Linux%20·%20macOS%20·%20Windows-0d1117?style=flat-square&labelColor=f5a623)
![MCP](https://img.shields.io/badge/protocol-MCP%20stdio-0d1117?style=flat-square&labelColor=f5a623)

Turn your **free Google Colab GPUs** (Tesla T4) into a private, multi-account compute cluster — headless, token-safe, with automatic failover between accounts. No browser after the one-time login. No GPU purchases.

</div>

---

## ✨ Highlights

| | |
|---|---|
| 🖥️ **Headless** | Provision GPU runtimes & run training straight from your agent. Browser is needed **once per account** (for sign-in). |
| 👥 **Multi-account** | Every Google account is an isolated profile — own token, own sessions. Add as many as you like. |
| 🔁 **Auto-failover** | A background monitor watches all accounts. On quota/limit/session death it relaunches the job on the next healthy account — other jobs never stop. |
| 🔐 **Token-safe** | Tokens live only in `~/.config/colab-cli/accounts/<name>/token.json` (600 permissions). Never uploaded anywhere. |
| 🔌 **Agent-agnostic** | Standard MCP over stdio — works with **any** MCP client. |

---

## 🚀 Quick start

```bash
# 1) Install Google's Colab CLI (once)
uv tool install google-colab-cli

# 2) Run the MCP server
python spark_gpu_mcp.py
```

### Connect your agent

<details>
<summary><b>Claude Code</b></summary>

```bash
claude mcp add spark-gpu -- python /abs/path/to/spark_gpu_mcp.py
# verify
claude mcp list
```

</details>

<details>
<summary><b>Cursor</b></summary>

Add to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "spark-gpu": {
      "command": "python",
      "args": ["/abs/path/to/spark_gpu_mcp.py"]
    }
  }
}
```

</details>

<details>
<summary><b>OpenCode</b></summary>

Add to `~/.config/opencode/opencode.json`:

```jsonc
{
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

> `"protocol": "legacy"` is required **only for OpenCode** (it probes a newer protocol first).

</details>

<details>
<summary><b>Any MCP client</b></summary>

Point your client at `python /abs/path/to/spark_gpu_mcp.py` — or use `npx`-style launchers:

```json
{ "command": "python", "args": ["/abs/path/to/spark_gpu_mcp.py"] }
```

</details>

---

## 🧪 First run (one-time login)

```
1. Ask your agent to call  account_begin_login(account:"main")
2. You open the returned Google URL → sign in → Approve
3. Paste the authorization code back → agent calls account_finish_login(code:"...")
4. Done → session_new(gpu:"T4") → session_exec → train 🚀
```

---

## 🛠 Tools

### Accounts
| Tool | What it does |
|---|---|
| `account_begin_login` | Start sign-in → returns the OAuth URL |
| `account_finish_login` | Submit the authorization code to finish login |
| `account_list` | All profiles + auth status + session counts |
| `account_remove` | Delete a profile (token + local metadata) |

### Sessions
| Tool | What it does |
|---|---|
| `session_new` | Provision a runtime — `gpu: "T4"` free / `"A100"`, `"L4"` paid |
| `session_list` / `session_status` | List sessions / inspect hardware & state |
| `session_exec` | Run code (or a local file via `file:`) on the VM |
| `session_install` | Install packages on the VM (uv → pip) |
| `session_stop` | Terminate a session & free the GPU |

### Files & Info
| Tool | What it does |
|---|---|
| `file_upload` / `file_download` / `file_list` | Move files to/from the VM |
| `usage` | Compute-unit balance |
| `sessions_all` | Every account at a glance |

---

## 🔁 Monitor — auto-failover

```bash
python spark_gpu_monitor.py --job mytrain --script train.py --gpu T4 --interval 60

python spark_gpu_monitor.py --status          # live state
# stop → write {"action":"stop"} to monitor_ctl.json
```

**How it decides:**
- probes each account with `usage` — quota errors / terminated sessions → account marked *limited*, 15-min backoff
- optional paid-balance guard: `--min-balance 10`
- when a job's session dies or creation is quota-blocked → fresh session on the **next healthy account**, job re-runs

**Best practice:** checkpoint your training (`torch.save`) and accept a `--resume` flag — failover then *resumes* instead of restarting.

---

## ⚠️ Anti-abuse note

Google disallows using multiple **free** accounts to farm/limit-bypass. Use this for legitimate setups (separate real accounts, family, paid plans) — abusing the free pool risks **account bans**. Free T4 sessions max out around ~12 h per session with unpublished weekly quotas.

---

## 📄 License

[MIT](LICENSE) · built with ⚡ by SPARKEDIX.

*Not affiliated with Google. Wraps the official `google-colab-cli`.*
