from __future__ import annotations

import json
import subprocess
from urllib.parse import quote

import httpx


FICTION_NICHES = {"horror stories", "mysteries", "motivation"}


def is_fiction_topic(niche: str) -> bool:
    return niche.lower().strip() in FICTION_NICHES


def search_public_sources(query: str, limit: int = 4) -> list[dict[str, str]]:
    headers = {"User-Agent": "TubeFlow-Shorts-AI/2.0 (local research tool)"}
    endpoint = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={quote(query)}&srlimit={limit}&format=json"
    try:
        response = httpx.get(endpoint, headers=headers, timeout=12)
        response.raise_for_status()
        results = response.json().get("query", {}).get("search", [])
    except (httpx.HTTPError, ValueError):
        try:
            completed = subprocess.run(
                ["curl", "-fsS", "-A", headers["User-Agent"], endpoint],
                capture_output=True,
                text=True,
                timeout=20,
                check=True,
            )
            results = json.loads(completed.stdout).get("query", {}).get("search", [])
        except (subprocess.SubprocessError, json.JSONDecodeError):
            return []

    sources: list[dict[str, str]] = []
    for item in results:
        title = item.get("title", "")
        snippet = item.get("snippet", "")
        if not title:
            continue
        sources.append(
            {
                "title": title,
                "url": f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'), safe='()/')}",
                "excerpt": snippet.replace("<span class=\"searchmatch\">", "").replace("</span>", ""),
                "source_type": "public-encyclopedia",
            }
        )
    return sources
