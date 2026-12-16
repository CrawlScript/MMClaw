---
name: web-search
description: Search the web using a configured search provider. Use when the user explicitly asks to search, look up current information, or needs real-time data such as news, prices, or recent events.
metadata:
  { "mmclaw": { "emoji": "🔍", "os": ["linux", "darwin", "win32"], "requires": { "bins": ["python3"] } } }
---
# Web Search Skill

Use this skill when the user explicitly asks to search the web or needs real-time information. Trigger phrases: "search", "look up", "latest", "current", "today", "find online", "what's the news on".

Do NOT trigger this skill proactively. Only search when the user clearly requests it or the question cannot be answered from existing knowledge.

DDGS is the default when there is no search configuration. It requires no API key and selects a search engine automatically on Python 3.9 and later. Python 3.8 uses the legacy DuckDuckGo client. SearXNG requires an instance URL with JSON output enabled.

Use the active provider. If it fails, report the error and stop. Switch providers only at the user's request.

## CLI Tool

All operations use:
```
python $MMCLAW_WORKSPACE/skills/web-search/web_search.py <command> [args]
```

## Preconditions

Run `status` first. Handle output codes:

| Output | Action |
|--------|--------|
| JSON with `"configured": true` | Ready to search |
| JSON with `"configured": false` | Follow the guidance for its `error` field below |
| `INVALID_CONFIG` or `NO_PROVIDER` | Ask the user to select a provider and run setup |
| `UNKNOWN_PROVIDER:<provider>` | Ask the user to select a supported provider |

```
python $MMCLAW_WORKSPACE/skills/web-search/web_search.py status
```

---

## Commands

### Check Status
```
python $MMCLAW_WORKSPACE/skills/web-search/web_search.py status
```

### Search
```
python $MMCLAW_WORKSPACE/skills/web-search/web_search.py search "<query>" [--count N] [--depth <depth>] [--topic <topic>] [--time-range <range>] [--include-domains <domains>] [--exclude-domains <domains>] [--raw-content]
```
Returns a JSON array of `{title, url, snippet}` objects (Tavily also includes `score` and optionally `raw_content`). Default count: 5.

**Tavily-only options** (ignored by other providers):

| Option | Values | Default | Description |
|--------|--------|---------|-------------|
| `--depth` | `ultra-fast`, `fast`, `basic`, `advanced` | `basic` | Search depth / relevance trade-off |
| `--topic` | `general`, `news` | `general` | Topic filter |
| `--time-range` | `day`, `week`, `month`, `year` | — | Restrict to recent results |
| `--include-domains` | comma-separated | — | Only return results from these domains |
| `--exclude-domains` | comma-separated | — | Exclude results from these domains |
| `--raw-content` | flag | false | Include full page content in results |

**Tips for Tavily:**
- Keep queries under 400 characters — write search terms, not prompts
- Use `--depth advanced` when precision matters (research); `--depth fast` when latency matters
- Use `--include-domains` to focus on trusted sources
- Use `--topic news` + `--time-range week` for current events

**IMPORTANT — always report results verbatim**: Present Title, URL, and key points from the results directly in your reply. If a result contains a specific version number, date, or fact, quote it exactly — do NOT paraphrase with vague terms like "recent" or "the latest version". Do NOT tell the user to check the output themselves.

### Setup

```sh
python "$MMCLAW_WORKSPACE/skills/web-search/web_search.py" setup ddgs
python "$MMCLAW_WORKSPACE/skills/web-search/web_search.py" setup searxng http://localhost:8080
python "$MMCLAW_WORKSPACE/skills/web-search/web_search.py" setup <provider> <api_key>
```

| Provider | Setup |
|---|---|
| `ddgs` | Optional. This is the default without a config file. |
| `searxng` | Enter your instance's base URL. Enable `json` in `search.formats` on the instance. |
| `tavily`, `serper`, `serpapi`, `brave` | Enter the provider's API key. |

Setup stores the selected provider and preserves settings for other providers.

## Error Handling

| Error | Action |
|---|---|
| `MISSING_DDGS_DEPENDENCY` | Install or reinstall MMClaw in the Python environment used to run the CLI. |
| `INVALID_SEARXNG_URL` | Run setup with a valid HTTP or HTTPS instance URL. |
| `NO_API_KEY:<provider>` or HTTP 401 on a keyed provider | Ask the user to configure a valid API key. |
| HTTP 403 on SearXNG | Check that the instance allows JSON output and that the agent can access it. |
| HTTP 429 | Report that the provider is rate limiting requests. |
| Timeout, network error, or invalid response | Report that the active provider could not complete the search. |
