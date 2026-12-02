"""
title: SpecStream Search
author: SpecStream
author_url: https://specstream.ai
git_url: https://github.com/Specstreamai/specstream-templates
description: The live web data engine. Search the live web and read pages with the SpecStream Search API and Extract API, with the page and read time behind each result.
required_open_webui_version: 0.6.31
version: 1.0.0
license: MIT
"""

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

from pydantic import BaseModel, Field

BASE_URL = "https://api.specstream.ai"


def _call(api_key: str, method: str, path: str, body: Optional[dict] = None, timeout: int = 60) -> dict:
    """One HTTPS call to the SpecStream API; returns the reply's `data` object."""
    if not api_key:
        raise RuntimeError("Add your SpecStream API key in this tool's Valves (Workspace, Agents & API at specstream.ai).")
    request = urllib.request.Request(
        BASE_URL + path,
        data=None if body is None else json.dumps(body).encode("utf-8"),
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "specstream-open-webui-community/1.0.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace") if exc.fp else ""
        try:
            message = (json.loads(text).get("error") or {}).get("message")
        except ValueError:
            message = None
        raise RuntimeError(message or f"SpecStream answered HTTP {exc.code}.") from None
    except (urllib.error.URLError, OSError, ValueError):
        raise RuntimeError("Could not reach SpecStream. Try again in a moment.") from None
    return payload.get("data", payload) if isinstance(payload, dict) else {}


async def _status(emitter: Any, text: str, done: bool = False) -> None:
    if emitter:
        await emitter({"type": "status", "data": {"description": text, "done": done}})


async def _cite(emitter: Any, url: str, title: str, text: str) -> None:
    if emitter and url:
        await emitter({"type": "citation", "data": {"document": [text or title or url],
                       "metadata": [{"source": url}], "source": {"name": title or url, "url": url}}})


class Tools:
    class Valves(BaseModel):
        api_key: str = Field(default="", description="SpecStream API key (starts with ss_live_). New accounts get $2 of credit, no card: specstream.ai", json_schema_extra={"input": {"type": "password"}})
        speed: str = Field(default="", description="Leave empty for the default search ($5 per 1,000), or 'fast' ($1 per 1,000).")
        max_sources: int = Field(default=8, description="Most sources handed to the model per search.")

    def __init__(self):
        self.valves = self.Valves()
        self.citation = False

    async def search_web(self, query: str, __event_emitter__: Any = None) -> str:
        """
        Search the live web for a question and return the answer, the best passages and the sources with their URLs.
        Use it for any fact that may have changed since the model was trained.

        :param query: The question in everyday words, in any language.
        """
        try:
            await _status(__event_emitter__, "Searching the live web")
            params = {"q": query, "passages": "true"}
            if self.valves.speed:
                params["speed"] = self.valves.speed
            data = await asyncio.to_thread(_call, self.valves.api_key, "GET", "/v1/web-search?" + urllib.parse.urlencode(params))
            sources = (data.get("sources") or [])[: max(1, self.valves.max_sources)]
            for s in sources:
                await _cite(__event_emitter__, s.get("url"), s.get("title"), s.get("snippet"))
            await _status(__event_emitter__, f"Read {len(sources)} sources", True)
            return json.dumps({
                "answer": data.get("answer"),
                "passages": data.get("passages"),
                "sources": [{k: s.get(k) for k in ("title", "url", "snippet", "published", "read_at")} for s in sources],
            }, ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "Search failed", True)
            return json.dumps({"error": str(exc)})

    async def read_pages(self, urls: list[str], __event_emitter__: Any = None) -> str:
        """
        Read the main text of 1 to 20 web pages, PDFs, Word or Excel files live.

        :param urls: The http or https addresses to read.
        """
        try:
            await _status(__event_emitter__, f"Reading {len(urls)} pages")
            data = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/extract", {"urls": urls[:20], "format": "markdown"})
            results = data.get("results") or []
            for r in results:
                if r.get("status") == "ok":
                    await _cite(__event_emitter__, r.get("url"), r.get("title"), (r.get("text") or "")[:500])
            await _status(__event_emitter__, "Pages read", True)
            return json.dumps([{k: r.get(k) for k in ("url", "status", "title", "published", "read_from", "text")} for r in results], ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "Read failed", True)
            return json.dumps({"error": str(exc)})
