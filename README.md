<div align="center">

<p><img src="https://img.shields.io/badge/⚡%20SPARK%20GPU-v2.0%20zero-setup-0d1117?style=for-the-badge&logo=lightning&logoColor=f5a623&labelColor=0d1117" alt="Spark GPU"></p>

# Free GPU compute for any coding agent

**Claude Code · Cursor · OpenCode · Gemini CLI — any MCP client.**

Turn free Google Colab GPUs into a **private, multi-account compute cluster** — headless, token-safe, with automatic failover.

<br>

<p>
<img src="https://img.shields.io/badge/license-MIT-f5a623?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/python-3.10%2B-f5a623?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/protocol-MCP%20stdio-f5a623?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/gpu-Tesla%20T4%20free-f5a623?style=flat-square&labelColor=0d1117">
</p>

</div>

<br>

<div align="center">

| | | | |
|---|---|---|---|
| <b>🖥️ Headless</b><br><sub>GPU runtimes from your agent.<br>Browser = once per account.</sub> | <b>👥 Multi-account</b><br><sub>Each Google account is an<br>isolated profile (token + sessions).</sub> | <b>🔁 Auto-failover</b><br><sub>Monitor relaunches jobs on the<br>next healthy account — nothing stops.</sub> | <b>🔐 Token-safe</b><br><sub>Tokens stay local, 600 perms.<br>Nothing ever uploaded.</sub> |

</div>

<br>

---

## 🚀 Quick start — **zero setup**

```bash
# 1) Run the MCP server (it installs everything itself — yes, really)
python spark_gpu_mcp.py
# or: ./spark-gpu.sh   (Linux/macOS)   ·   spark-gpu.cmd (Windows)
```

> ⚡ On first GPU use, the server creates a **private isolated runtime** — it
> auto-installs Google's Colab CLI + OAuth libraries into its own venv. You
> never install anything manually. Then connect your agent ↓

### Connect your agent

<details>
<summary><b>🟠 Claude Code</b></summary>

```bash
claude mcp add spark-gpu -- python /abs/path/to/spark_gpu_mcp.py
claude mcp list
```

</details>

<details>
<summary><b>🟢 Cursor</b></summary>

`.cursor/mcp.json`:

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
<summary><b>🔵 OpenCode</b></summary>

`~/.config/opencode/opencode.json`:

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
<summary><b>⚪ Any MCP client</b></summary>

Point your client at `python /abs/path/to/spark_gpu_mcp.py`:

```json
{ "command": "python", "args": ["/abs/path/to/spark_gpu_mcp.py"] }
```

</details>

---

## 🧪 First run — one-time login

```
1. Ask your agent to call   account_begin_login(account:"main")
2. Open the returned Google URL → sign in → Approve
3. Paste the authorization code → agent calls account_finish_login(code:"...")
4. Done → session_new(gpu:"T4") → session_exec → train 🚀
```

---

## 🛠️ Tools

### 👤 Accounts
| Tool | Description |
|---|---|
| `account_begin_login` | Start sign-in → returns OAuth URL |
| `account_finish_login` | Submit authorization code to finish login |
| `account_list` | Profiles + auth status + session counts |
| `account_remove` | Delete a profile |

### 💻 Sessions
| Tool | Description |
|---|---|
| `session_new` | Provision runtime — `gpu:"T4"` free / `"A100"`, `"L4"` paid |
| `session_list` / `session_status` | List / inspect hardware |
| `session_exec` | Run code or local file on the VM |
| `session_install` | Install packages (uv → pip) |
| `session_stop` | Terminate + free GPU |

### 📁 Files & info
| Tool | Description |
|---|---|
| `file_upload` / `file_download` / `file_list` | Move files to/from the VM |
| `usage` | Compute-unit balance |
| `sessions_all` | Every account at a glance |

---

## 🔁 Monitor — auto-failover

```bash
python spark_gpu_monitor.py --job mytrain --script train.py --gpu T4 --interval 60
python spark_gpu_monitor.py --status            # live state
# stop → write {"action":"stop"} to monitor_ctl.json
```

| | |
|---|---|
| <b>🔍 Probes</b><br><sub>`usage` per account — quota errors / terminated sessions → marked <i>limited</i>, 15-min backoff</sub> | <b>🔀 Failover</b><br><sub>session dead or creation blocked → fresh session on next healthy account, job re-runs</sub> |
| <b>💰 Paid guard</b><br><sub>optional `--min-balance 10` for paid plans</sub> | <b>📦 Resume-ready</b><br><sub>checkpoint your training → failover <i>resumes</i> instead of restarting</sub> |

---

## ⚠️ Anti-abuse note

Google disallows using multiple **free** accounts to farm / limit-bypass. Use this for legitimate setups (separate real accounts, family, paid plans) — abusing the free pool risks **account bans**. Free T4 sessions max out around ~12 h per session with unpublished weekly quotas.

---

<div align="center">

<br>

| | |
|---|---|
| <b>⚡ Spark GPU</b><br><sub>Headless multi-account Colab MCP</sub> | <b>📄 License</b><br><sub>[MIT](LICENSE) · © 2026 SPARKEDIX</sub> |

<sub>*Not affiliated with Google. Wraps the official `google-colab-cli`.*</sub>

</div>
