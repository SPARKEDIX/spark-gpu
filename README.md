<div align="center">

<br>

<img width="140" src="https://img.shields.io/badge/⚡%20SPARK%20GPU-%202.0%20·%20ZERO%20SETUP-0d1117?style=for-the-badge&labelColor=0d1117&color=f5a623" alt="SPARK GPU">

<h1 style="background:linear-gradient(90deg,#f5a623,#ffd28a,#58a6ff); -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; font-size:44px; margin:12px 0 4px; letter-spacing:-1px; font-weight:800;">Spark GPU</h1>

<p style="font-size:16px; color:#8b949e; margin:0 0 18px;">
Free GPU compute for <b style="color:#e6edf3">any coding agent</b> — Claude Code · Cursor · OpenCode · Gemini CLI · anything MCP.
</p>

<p>
<img src="https://img.shields.io/badge/license-MIT-e6edf3?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/python-3.10%2B-e6edf3?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/gpu-Tesla%20T4%20(free)-e6edf3?style=flat-square&labelColor=0d1117">
<img src="https://img.shields.io/badge/protocol-MCP%20stdio-e6edf3?style=flat-square&labelColor=0d1117">
</p>

<p>
<img src="https://img.shields.io/github/stars/SPARKEDIX/spark-gpu?style=flat-square&labelColor=0d1117&color=f5a623">
<img src="https://img.shields.io/github/forks/SPARKEDIX/spark-gpu?style=flat-square&labelColor=0d1117&color=f5a623">
<img src="https://img.shields.io/github/issues/SPARKEDIX/spark-gpu?style=flat-square&labelColor=0d1117&color=58a6ff">
<img src="https://img.shields.io/github/last-commit/SPARKEDIX/spark-gpu?style=flat-square&labelColor=0d1117&color=58a6ff">
</p>

<br>

<table align="center" style="border-collapse:separate; border-spacing:10px;">
<tr>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:14px; padding:18px 22px; min-width:130px;">
<div style="font-size:26px;">🖥️</div>
<div style="font-size:15px; color:#e6edf3; font-weight:700;">Headless</div>
<div style="font-size:12px; color:#8b949e;">GPU runtimes from your agent.<br>Browser = once per account.</div>
</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:14px; padding:18px 22px; min-width:130px;">
<div style="font-size:26px;">👥</div>
<div style="font-size:15px; color:#e6edf3; font-weight:700;">Multi-account</div>
<div style="font-size:12px; color:#8b949e;">Each Google account is an<br>isolated profile — token + sessions.</div>
</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:14px; padding:18px 22px; min-width:130px;">
<div style="font-size:26px;">🔁</div>
<div style="font-size:15px; color:#e6edf3; font-weight:700;">Auto-failover</div>
<div style="font-size:12px; color:#8b949e;">Jobs switch to the next healthy<br>account — nothing stops.</div>
</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:14px; padding:18px 22px; min-width:130px;">
<div style="font-size:26px;">🔐</div>
<div style="font-size:15px; color:#e6edf3; font-weight:700;">Token-safe</div>
<div style="font-size:12px; color:#8b949e;">Tokens stay local & private.<br>Never uploaded anywhere.</div>
</td>
</tr>
</table>

</div>

---

## ⚡ Zero setup — just run it

<pre style="background:#0d1117; border:1px solid #30363d; border-radius:10px; padding:14px 18px; color:#7ee787; font-size:13px; line-height:1.6;"><code># The server installs everything itself (private runtime venv).
# No manual installs. No terminal setup. Ever.
$ python spark_gpu_mcp.py        # or ./spark-gpu.sh / spark-gpu.cmd
</code></pre>

<p style="color:#8b949e; font-size:13px;">
💡 First GPU call takes ~1–2 min (one-time auto-install). After that — fast.
</p>

## 🔌 Connect your agent

<table style="border-collapse:separate; border-spacing:8px;">
<tr>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 16px; width:50%;">
<b style="color:#f5a623;">🟠 Claude Code</b>
<pre style="background:#0d1117; border:0; border-radius:8px; padding:10px; margin:8px 0 0; color:#e6edf3; font-size:12px; line-height:1.5;"><code>claude mcp add spark-gpu -- \
  python /abs/path/to/spark_gpu_mcp.py</code></pre>
</td>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 16px; width:50%;">
<b style="color:#3fb950;">🟢 Cursor</b>
<pre style="background:#0d1117; border:0; border-radius:8px; padding:10px; margin:8px 0 0; color:#e6edf3; font-size:12px; line-height:1.5;"><code>// .cursor/mcp.json
{ "mcpServers": {
    "spark-gpu": {
      "command": "python",
      "args": ["/abs/path/to/spark_gpu_mcp.py"]
    } } }</code></pre>
</td>
</tr>
<tr>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 16px; width:50%;">
<b style="color:#58a6ff;">🔵 OpenCode</b>
<pre style="background:#0d1117; border:0; border-radius:8px; padding:10px; margin:8px 0 0; color:#e6edf3; font-size:12px; line-height:1.5;"><code>// ~/.config/opencode/opencode.json
{ "mcp": { "servers": {
    "spark-gpu": {
      "type": "local",
      "command": ["python",
        "/abs/path/to/spark_gpu_mcp.py"],
      "protocol": "legacy"
    } } } }</code></pre>
<sub style="color:#8b949e;">`"protocol": "legacy"` only for OpenCode</sub>
</td>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 16px; width:50%;">
<b style="color:#e6edf3;">⚪ Any MCP client</b>
<pre style="background:#0d1117; border:0; border-radius:8px; padding:10px; margin:8px 0 0; color:#e6edf3; font-size:12px; line-height:1.5;"><code>{ "command": "python",
  "args": ["/abs/path/to/spark_gpu_mcp.py"] }</code></pre>
</td>
</tr>
</table>

## 🧪 First run — one-time login

<table style="border-collapse:separate; border-spacing:8px;">
<tr>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:12px;">
<div style="font-size:20px; font-weight:800; color:#f5a623;">1</div>
<div style="font-size:13px; color:#e6edf3;">Agent calls<br><code style="color:#7ee787;">account_begin_login</code></div>
</td>
<td align="center" style="font-size:24px; color:#8b949e;">➜</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:12px;">
<div style="font-size:20px; font-weight:800; color:#f5a623;">2</div>
<div style="font-size:13px; color:#e6edf3;">You open URL →<br>sign in → approve</div>
</td>
<td align="center" style="font-size:24px; color:#8b949e;">➜</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:12px;">
<div style="font-size:20px; font-weight:800; color:#f5a623;">3</div>
<div style="font-size:13px; color:#e6edf3;">Paste code →<br><code style="color:#7ee787;">account_finish_login</code></div>
</td>
<td align="center" style="font-size:24px; color:#8b949e;">➜</td>
<td align="center" style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:12px;">
<div style="font-size:20px; font-weight:800; color:#f5a623;">4</div>
<div style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">session_new(gpu:"T4")</code><br>→ train 🚀</div>
</td>
</tr>
</table>

---

## 🛠️ Tools

<table style="border-collapse:separate; border-spacing:8px;">
<tr>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 18px; width:50%; vertical-align:top;">
<b style="color:#f5a623;">👤 Accounts</b><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">account_begin_login</code> — start sign-in → OAuth URL</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">account_finish_login</code> — submit code, finish</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">account_list</code> — profiles + auth + sessions</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">account_remove</code> — delete a profile</span>
</td>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 18px; width:50%; vertical-align:top;">
<b style="color:#f5a623;">💻 Sessions</b><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">session_new</code> — T4 free / A100 · L4 paid</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">session_list</code> · <code style="color:#7ee787;">session_status</code> — inspect</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">session_exec</code> — code or file on VM</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">session_install</code> · <code style="color:#7ee787;">session_stop</code></span>
</td>
</tr>
<tr>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 18px; width:50%; vertical-align:top;">
<b style="color:#f5a623;">📁 Files & info</b><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">file_upload</code> / <code style="color:#7ee787;">file_download</code> / <code style="color:#7ee787;">file_list</code></span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">usage</code> — compute-unit balance</span><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">sessions_all</code> — every account at a glance</span>
</td>
<td style="background:#161b22; border:1px solid #30363d; border-radius:12px; padding:14px 18px; width:50%; vertical-align:top;">
<b style="color:#f5a623;">🩺 Runtime</b><br>
<span style="font-size:13px; color:#e6edf3;"><code style="color:#7ee787;">runtime_status</code> — bootstrap state + venv ready?</span>
</td>
</tr>
</table>

---

## 🔁 Monitor — auto-failover

<pre style="background:#0d1117; border:1px solid #30363d; border-radius:10px; padding:14px 18px; color:#79c0ff; font-size:13px; line-height:1.6;"><code>$ python spark_gpu_monitor.py --job mytrain --script train.py \
    --gpu T4 --interval 60
$ python spark_gpu_monitor.py --status            # live state</code></pre>

<table style="border-collapse:separate; border-spacing:8px;">
<tr>
<td style="background:#161b22; border-left:3px solid #f5a623; border-radius:8px; padding:12px 16px; width:50%;">
<b style="color:#e6edf3;">🔍 Probes</b><br>
<sub style="color:#8b949e;">`usage` per account — quota errors / terminated sessions → marked <i>limited</i>, 15-min backoff</sub>
</td>
<td style="background:#161b22; border-left:3px solid #f5a623; border-radius:8px; padding:12px 16px; width:50%;">
<b style="color:#e6edf3;">🔀 Failover</b><br>
<sub style="color:#8b949e;">session dead or creation blocked → fresh session on next healthy account, job re-runs</sub>
</td>
</tr>
<tr>
<td style="background:#161b22; border-left:3px solid #58a6ff; border-radius:8px; padding:12px 16px; width:50%;">
<b style="color:#e6edf3;">💰 Paid guard</b><br>
<sub style="color:#8b949e;">optional `--min-balance 10` for paid plans</sub>
</td>
<td style="background:#161b22; border-left:3px solid #58a6ff; border-radius:8px; padding:12px 16px; width:50%;">
<b style="color:#e6edf3;">📦 Resume-ready</b><br>
<sub style="color:#8b949e;">checkpoint your training → failover <i>resumes</i> instead of restarting</sub>
</td>
</tr>
</table>

---

## ⚠️ Anti-abuse note

<p style="background:#161b22; border:1px solid #30363d; border-radius:10px; padding:14px 18px; color:#8b949e; font-size:13px;">
Google disallows using multiple <b style="color:#e6edf3">free</b> accounts to farm / limit-bypass.
Use this for legitimate setups (separate real accounts, family, paid plans) — abusing the free pool risks
<b style="color:#f85149">account bans</b>. Free T4 sessions max out around ~12 h per session with unpublished weekly quotas.
</p>

---

<div align="center">

<br>

<p>
<a href="LICENSE" style="background:#161b22; border:1px solid #30363d; border-radius:8px; padding:8px 18px; color:#e6edf3; text-decoration:none; font-size:13px;">📄 MIT License</a>
&nbsp;&nbsp;
<a href="https://github.com/SPARKEDIX/spark-gpu/stargazers" style="background:#f5a623; border:0; border-radius:8px; padding:8px 18px; color:#0d1117; text-decoration:none; font-size:13px; font-weight:700;">⭐ Star on GitHub</a>
</p>

<p style="font-size:12px; color:#8b949e;">
Built with ⚡ by SPARKEDIX · <i>Not affiliated with Google.</i><br>
Wraps the official <code style="color:#7ee787;">google-colab-cli</code>.
</p>

</div>
