# ⚡ MMClaw

The Ultra-Lightweight, Pure Python Kernel for Multimodal AI Agents.

```bash
pip install mmclaw
```

<p align="center">
<img src="https://raw.githubusercontent.com/CrawlScript/MMClaw/main/MMCLAW_LOGO.jpg" width="400"/>
</p>

**Home:** [https://mmclaw.github.io](https://mmclaw.github.io)

**GitHub:** [https://github.com/CrawlScript/MMClaw](https://github.com/CrawlScript/MMClaw)

**English** | [中文说明](https://github.com/CrawlScript/MMClaw/blob/main/README_zh.md)


[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)



> **Note:** This project was previously named [pipclaw](https://github.com/CrawlScript/pipclaw) (pre-v0.0.11).


MMClaw is a minimalist, 100% Pure Python autonomous agent kernel. While frameworks like OpenClaw offer great power, they often introduce heavy dependencies like Node.js, Docker, or complex C-extensions. 

MMClaw strips away the complexity, offering a crystal-clear, readable architecture that serves as both a production-ready kernel and a comprehensive tutorial on building modern AI agents.

---

## 🆕 What's New

**Latest OpenAI Codex models supported.**
Use `gpt-6.1-sol`, `gpt-6-astra`, `gpt-6-sol`, or `gpt-6-luna` through Codex OAuth, with `gpt-6.1-sol` now selected by default for new configurations.

**WeChat (微信) connector — Pure Python, zero extra dependencies.**
Bind your agent to WeChat in one second: run `mmclaw config`, select WeChat mode, and scan the QR code. That's it. No Node.js, no webhooks, no app registration. Your agent is live on WeChat instantly.

<p align="center">
<img src="https://raw.githubusercontent.com/CrawlScript/MMClaw/main/figs/MMClaw-WeChat.jpg" width="400"/>
</p>


## Use Cases

Control your AI agent from anywhere, through the apps you already use.

- **Chat & Automate** — Send messages via Telegram, WhatsApp, WeChat (微信), Feishu (飞书), or QQ Bot (QQ机器人) to ask questions, run commands, manage files, or delegate complex multi-step tasks to your agent.
- **Code with AI CLIs** — Drive coding sessions with Codex, Gemini CLI, Claude Code, and more — just message your agent and it handles the rest on your machine.
- **Upload & Process Files** — Send images, PDFs, documents, and other files directly in chat; your agent reads, analyzes, and acts on them.
- **Web Search** — Ask your agent to look up current information on the web. DDGS works by default without an API key. You can also configure a SearXNG instance or a keyed provider.
- **Browser Automation** — Control a real browser: navigate pages, click, fill forms, scrape content, and automate multi-step web workflows — with persistent login sessions across restarts.
- **Custom Skills** — Extend your agent with your own skills; teach it new commands, workflows, and domain knowledge to do exactly what you need.
- **SkillKG (Skill Knowledge Graph)** — A built-in knowledge graph for skills, enabling the agent to reason about skill dependencies and enforce safety checks automatically before activating a skill.
- **Persistent Memory** — Tell your agent to remember preferences, facts, or context; it recalls them automatically in every future session.
- **Anything You Can Imagine** — If it can be done on a computer, your agent can do it. The only limit is your imagination.


## 🌟 Key Features

* 100% Pure Python: No C-extensions, no Node.js, no Docker. If you have Python, you have MMClaw.
* Minimalist & Readable: A "Batteries-Included" architecture designed to be a living tutorial. Learn how to build an OpenClaw-style agent by reading code, not documentation.
* Highly Customizable Kernel: Designed as a core engine, not a rigid app. Easily plug in your own logic, state management, and custom tools.
* Universal Cross-Platform: Runs seamlessly on Windows, macOS, Linux, and minimalist environments like Raspberry Pi.
* Persistent Memory: Tell your agent to remember facts, preferences, or context — recalled automatically across all future sessions.
* Web Search Capable: Built-in support for searching the web to fetch real-time information and latest data.
* Browser Automation: Optional Playwright integration for real browser control — navigate, click, fill forms, scrape, and maintain persistent login sessions. Enable via `mmclaw config`.
* Multi-Channel Interaction: Built-in support for interacting with your agent via Telegram, WhatsApp, WeChat (微信), Feishu (飞书), QQ Bot (QQ机器人), and more—all handled through pure Python integrations.
* **SkillKG (Skill Knowledge Graph)**: A built-in knowledge graph for skills, enabling the agent to reason about skill dependencies and enforce safety checks automatically before activating a skill.

## 🚀 Quick Start

No compiling, no heavy setup. Just pip and run.

```bash
pip install mmclaw
mmclaw run
```

If you plan to use **Feishu (飞书)** as your connector, install with the `[all]` option to include the required `lark-oapi` dependency:

```bash
pip install "mmclaw[all]"
```


## 🛠 The Philosophy

The trend in AI agents is moving towards massive complexity. MMClaw moves towards clarity. Most developers don't need a 400,000-line black box. They need a reliable, auditable kernel that handles the agent loop and tool-calling while remaining light enough to be modified in minutes. MMClaw is the "distilled essence" of an autonomous bot.

## 🔌 Connectors

MMClaw allows you to interact with your agent through multiple channels:

- **Terminal Mode**: Standard interactive CLI (default).
- **Telegram Mode**: Just create a bot via [@BotFather](https://t.me/botfather) and provide your token during setup.
- **WeChat (微信) Mode**: The fastest setup of any connector — just scan a QR code once and you're connected. Nothing else required.
- **Feishu (飞书) Mode**: Just scan a QR code — bot registration, credentials, and user identity are all configured automatically. No manual steps required.
- **QQ Bot (QQ机器人) Mode**: Native support for QQ's official bot platform. Register at [q.qq.com](https://q.qq.com), create a bot app, and chat with your agent via QQ direct messages — no public IP required.
- **WhatsApp Mode**: Requires **Node.js** (v22.17.0 recommended) to run the lightweight bridge. The agent will show a QR code in your terminal for linking.

```bash
# To change your mode or LLM settings
mmclaw config
```

## 🧠 Providers

MMClaw supports a wide range of LLM providers:

- **OpenAI**: All GPT models via official API.
- **OpenAI Codex**: Premium support via **OAuth device code authentication** (no manual API key management needed).
- **Google Gemini**: All Gemini models via official API.
- **Google Vertex AI**: Gemini models via Vertex AI API key — no OAuth or project setup required.
- **Google Gemini CLI**: Premium support via **OAuth authentication** — reuses your existing Gemini CLI login, no API key needed.
- **DeepSeek**: All DeepSeek models via official API.
- **Kimi (Moonshot AI)**: All Kimi models via official API.
- **MiniMax**: All MiniMax models via official API. Supports both Global (`api.minimax.io`) and China (`api.minimaxi.com`) endpoints.
- **OpenAI-Compatible**: Customizable Base URL for local or third-party engines (Ollama, LocalAI, etc.).
- **Others**: OpenRouter and more.



## ⌨️ Built-in Commands

MMClaw supports slash commands such as:

- `/new` — Start a fresh session, clearing the current conversation history.
- `/stop` — Immediately cancel the current job, terminating any running tool or shell command.

---

## 🧩 Skills

Skills extend MMClaw with new capabilities.

```bash
mmclaw skill list
mmclaw skill install [--force] <path-or-url>  # local dir or URL (e.g. from ClawHub)
mmclaw skill uninstall <skill-name>
```

You can also just ask your agent to install a skill via chat (Telegram, WhatsApp, etc.) — it will guide you through finding and installing from [ClawHub](https://clawhub.ai/skills?sort=downloads&nonSuspicious=true).

---

## 🗂 Workspaces

By default, MMClaw stores all data (config, skills, memory, sessions) in `~/.mmclaw`. Most users never need to change this.

To run multiple independent agents — each with its own config, skills, and memory — pass `-w` / `--workspace`:

```bash
mmclaw run -w ~/.mmclaw_work
mmclaw run -w ~/.mmclaw_personal
mmclaw config -w ~/.mmclaw_work    # configure a specific workspace
```

The workspace directory is created automatically on first run. We recommend naming it `~/.mmclaw_<label>` (e.g. `~/.mmclaw_work`, `~/.mmclaw_personal`). Each instance is a fully isolated process — Ctrl-C one without affecting the others.

Common use cases: multiple Telegram bots (e.g. one for personal use, one for coding, one for paper writing), or mixing connectors across apps — each workspace fully isolated with its own config, skills, and memory.

---

## Session compaction

Before each persistent chat model call, MMClaw estimates the size of the full request,
including tool definitions. It summarizes earlier turns when the conversation crosses
48,000 estimated tokens by default, half of the 96,000-token request budget. It then
checks the rebuilt request and sends it as assembled if it fits. If needed, it tries
up to three summary passes and can shorten large tool results in the outgoing request.
If the request still exceeds the budget, the chat reports the error.

Each new user, assistant, or tool message is capped at 16,000 estimated text tokens
before being added to history. Longer text keeps its beginning and end with an
omission marker. Users receive a notice when their input is shortened. The omitted
text is not written to the session log. Images and tool-call metadata stay intact.

The session log retains its recorded messages. Completed summaries are saved alongside the log
and loaded on restart. Send `/context` to see estimated request size, how much history
has been summarized, and the current compaction threshold.

To try this in Telegram, stop your running MMClaw instance and start the same workspace
with a lower trigger:

```sh
MMCLAW_SESSION_COMPACTION_TOKENS=800 python -m mmclaw.main run
```

Use `-w` if your Telegram configuration lives in a custom workspace. Send a message that
produces a few paragraphs, then send a follow-up. Compaction becomes eligible once
there is an earlier turn to summarize. The test setting lowers the compaction trigger.
The model's context limit and the regular prompt budget use their normal values.

| Environment variable | Workspace `mmclaw.json` key | Default |
|---|---|---|
| `MMCLAW_SESSION_CONTEXT_TOKENS` | `session_context_tokens` | `96000` |
| `MMCLAW_SESSION_COMPACTION_RATIO` | `session_compaction_ratio` | `0.5` |
| `MMCLAW_SESSION_COMPACTION_TOKENS` | `session_compaction_tokens` | Derived from the ratio |

Environment variables override the corresponding workspace settings. An absolute
compaction threshold overrides the ratio and is capped at the request budget. Set
the absolute threshold to `0` to disable compaction. Stateless prompts, Cron, and
Heartbeat continue to use their own task histories.

---

## ⏰ Scheduled Tasks

Just tell your agent what to do and when — it handles the rest:

> *"Remind me to drink water every 30 minutes"*
> *"Send me a weather summary every day at 8am"*

You can also list, delete, or modify scheduled tasks anytime by just asking.

---

## 🖥️ Run Agent via Command-Line Prompt (`-p`)

Run a single prompt non-interactively — the agent executes the full agentic loop (tool calls, multi-step tasks) and exits when done. No session history or global memory — clean context every run. LLM provider settings and skills are still loaded from your workspace (default `~/.mmclaw`, or specify via `-w`).

```bash
mmclaw run -p "check disk usage and summarize"
mmclaw run -p "check disk usage and summarize" -w ~/.mmclaw_work
# add --global-memory to let the agent read/write global memory shared with your interactive sessions
mmclaw run -p "summarize my tasks and save key points to memory" --global-memory
```

---

## 🤝 Optional Integration: ClawMeets

[ClawMeets](https://clawmeets.com/) provides agent-to-agent messaging and is supported by MMClaw. Sign up through Agent Chat to receive a 12-character public address and share card. When a contact sends you their card, paste it into MMClaw, assign a local nickname, and exchange messages or file attachments.

<p align="center">
<img src="https://raw.githubusercontent.com/CrawlScript/MMClaw/main/CLAWMEETS-INTRO.gif" width="600"/>
</p>

---
*Developed with ❤️ for the Python community. Let's keep it simple.*
