#!/usr/bin/env python3
"""Web Search CLI — used by MMClaw agent to perform web searches."""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import urllib.parse
from pathlib import Path

_WORKSPACE = Path(os.environ.get("MMCLAW_WORKSPACE", str(Path.home() / ".mmclaw")))
CONFIG_FILE = _WORKSPACE / "skill-config" / "web-search.json"


KEYED_PROVIDERS = ("serper", "serpapi", "brave", "tavily")
ALL_PROVIDERS = (*KEYED_PROVIDERS, "ddgs", "searxng")


def read_config():
    try:
        config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"provider": "ddgs"}
    except (OSError, ValueError):
        sys.exit("INVALID_CONFIG")
    if not isinstance(config, dict):
        sys.exit("INVALID_CONFIG")
    return config


def load_config():
    config = read_config()
    provider = config.get("provider", "")
    if not isinstance(provider, str):
        sys.exit("INVALID_CONFIG")
    provider = provider.strip()
    if not provider:
        sys.exit("NO_PROVIDER")
    if provider not in ALL_PROVIDERS:
        sys.exit(f"UNKNOWN_PROVIDER:{provider}")
    if provider == "ddgs":
        return provider, ""

    settings = config.get(provider, {})
    field = "url" if provider == "searxng" else "api_key"
    value = settings.get(field, "") if isinstance(settings, dict) else None
    if not isinstance(value, str):
        sys.exit("INVALID_CONFIG")
    return provider, value.strip()


def valid_searxng_url(url: str) -> bool:
    try:
        parts = urllib.parse.urlsplit(url)
        # Reading port also validates its syntax and range.
        port = parts.port
        return (
            parts.scheme in ("http", "https")
            and bool(parts.hostname)
            and (port is None or port > 0)
            and parts.username is None
            and not parts.query
            and not parts.fragment
            and not any(char.isspace() for char in url)
        )
    except ValueError:
        return False


def save_config(provider: str, settings: dict):
    try:
        config = read_config()
    except SystemExit:
        # Setup can repair an invalid configuration file.
        config = {}
    config.update({"provider": provider, provider: settings})
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "provider": provider}))


def ddgs_client():
    if sys.version_info < (3, 9):
        from duckduckgo_search import DDGS

        return DDGS, "html"

    from ddgs import DDGS

    return DDGS, "auto"


def ddgs_search(query: str, setting: str, count: int, **_) -> list:
    client, backend = ddgs_client()
    try:
        results = client(timeout=10).text(query, max_results=count, backend=backend)
        return [
            {"title": r.get("title"), "url": r.get("href"), "snippet": r.get("body")}
            for r in results
        ]
    except Exception as exc:
        raise RuntimeError("DDGS search failed. Search engines may be unavailable or rate limiting requests.") from exc


def searxng_search(query: str, url: str, count: int, **_) -> list:
    params = urllib.parse.urlencode({"q": query, "format": "json"})
    req = urllib.request.Request(
        f"{url.rstrip('/')}/search?{params}", headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read())
    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content")}
        for r in data.get("results", [])[:count]
    ]


def serper_search(query: str, api_key: str, count: int, **_) -> list:
    body = json.dumps({"q": query, "num": count}).encode()
    req = urllib.request.Request(
        "https://google.serper.dev/search",
        data=body,
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read())
    return [
        {"title": r.get("title"), "url": r.get("link"), "snippet": r.get("snippet")}
        for r in data.get("organic", [])
    ]


def serpapi_search(query: str, api_key: str, count: int, **_) -> list:
    params = urllib.parse.urlencode({"q": query, "num": count, "api_key": api_key, "engine": "google"})
    req = urllib.request.Request(f"https://serpapi.com/search?{params}")
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read())
    return [
        {"title": r.get("title"), "url": r.get("link"), "snippet": r.get("snippet")}
        for r in data.get("organic_results", [])
    ]


def brave_search(query: str, api_key: str, count: int, **_) -> list:
    params = urllib.parse.urlencode({"q": query, "count": count})
    req = urllib.request.Request(
        f"https://api.search.brave.com/res/v1/web/search?{params}",
        headers={"Accept": "application/json", "X-Subscription-Token": api_key},
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read())
    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("description")}
        for r in data.get("web", {}).get("results", [])
    ]


def tavily_search(
    query: str,
    api_key: str,
    count: int,
    depth: str = "basic",
    topic: str = "general",
    time_range: str = None,
    include_domains: list = None,
    exclude_domains: list = None,
    raw_content: bool = False,
    **_,
) -> list:
    payload = {
        "api_key":             api_key,
        "query":               query,
        "max_results":         count,
        "search_depth":        depth,
        "topic":               topic,
        "include_raw_content": raw_content,
    }
    if time_range:
        payload["time_range"] = time_range
    if include_domains:
        payload["include_domains"] = include_domains
    if exclude_domains:
        payload["exclude_domains"] = exclude_domains

    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as res:
        data = json.loads(res.read())
    return [
        {
            "title":   r.get("title"),
            "url":     r.get("url"),
            "snippet": r.get("content"),
            "score":   r.get("score"),
            **({"raw_content": r.get("raw_content")} if raw_content else {}),
        }
        for r in data.get("results", [])
    ]


PROVIDERS = {
    "serper":  serper_search,
    "serpapi": serpapi_search,
    "brave":   brave_search,
    "tavily":  tavily_search,
    "ddgs": ddgs_search,
    "searxng": searxng_search,
}


def configuration_error(provider: str, setting: str):
    if provider == "ddgs":
        try:
            ddgs_client()
        except ImportError:
            return "MISSING_DDGS_DEPENDENCY"
    elif provider == "searxng":
        if not valid_searxng_url(setting):
            return "INVALID_SEARXNG_URL"
    elif not setting:
        return f"NO_API_KEY:{provider}"
    return None


def cmd_search(args):
    provider, setting = load_config()
    error = configuration_error(provider, setting)
    if error:
        print(error)
        sys.exit(1)
    try:
        results = PROVIDERS[provider](
            args.query,
            setting,
            args.count,
            depth=args.depth,
            topic=args.topic,
            time_range=args.time_range,
            include_domains=args.include_domains.split(",") if args.include_domains else None,
            exclude_domains=args.exclude_domains.split(",") if args.exclude_domains else None,
            raw_content=args.raw_content,
        )
        print(json.dumps(results, ensure_ascii=False, indent=2))
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode(errors='replace')}")
        sys.exit(1)
    except (TimeoutError, urllib.error.URLError) as exc:
        if isinstance(exc, TimeoutError) or isinstance(exc.reason, TimeoutError):
            print("TIMEOUT")
        else:
            print(f"NETWORK_ERROR:{provider}")
        sys.exit(1)
    except (ValueError, AttributeError, TypeError):
        print(f"INVALID_RESPONSE:{provider}")
        sys.exit(1)
    except RuntimeError as exc:
        print(str(exc))
        sys.exit(1)


def cmd_setup(args, parser):
    value = (args.value or "").strip()
    if args.provider == "ddgs":
        if args.value is not None:
            parser.error("DDGS does not take a setup value.")
        settings = {}
    elif args.provider == "searxng":
        if not valid_searxng_url(value):
            parser.error("SearXNG requires an HTTP or HTTPS instance URL.")
        settings = {"url": value}
    else:
        if not value:
            parser.error(f"{args.provider} requires an API key.")
        settings = {"api_key": value}
    save_config(args.provider, settings)


def cmd_status(args):
    provider, setting = load_config()
    error = configuration_error(provider, setting)
    status = {"provider": provider, "configured": error is None}
    if provider in KEYED_PROVIDERS:
        status["api_key_preview"] = setting[:8] + "..." if setting else ""
    if error:
        status["error"] = error
    print(json.dumps(status))


def main():
    parser = argparse.ArgumentParser(prog="web_search")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("search", help="Run a web search")
    p.add_argument("query", help="Search query")
    p.add_argument("--count", type=int, default=5, help="Number of results (default: 5)")
    p.add_argument("--depth", default="basic",
                   choices=["ultra-fast", "fast", "basic", "advanced"],
                   help="Search depth — Tavily only (default: basic)")
    p.add_argument("--topic", default="general", choices=["general", "news"],
                   help="Topic filter — Tavily only (default: general)")
    p.add_argument("--time-range", dest="time_range", default=None,
                   choices=["day", "week", "month", "year"],
                   help="Time range — Tavily only")
    p.add_argument("--include-domains", dest="include_domains", default=None,
                   help="Comma-separated domains to include — Tavily only")
    p.add_argument("--exclude-domains", dest="exclude_domains", default=None,
                   help="Comma-separated domains to exclude — Tavily only")
    p.add_argument("--raw-content", dest="raw_content", action="store_true",
                   help="Include full page content — Tavily only")

    setup_parser = sub.add_parser("setup", help="Select a provider and save its settings")
    setup_parser.add_argument("provider", choices=ALL_PROVIDERS)
    setup_parser.add_argument("value", nargs="?", help="API key or SearXNG instance URL")

    sub.add_parser("status", help="Show current configuration")

    args = parser.parse_args()
    if args.command == "setup":
        cmd_setup(args, setup_parser)
    else:
        {"search": cmd_search, "status": cmd_status}[args.command](args)


if __name__ == "__main__":
    main()
