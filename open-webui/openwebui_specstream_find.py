"""
title: SpecStream Deep Search
author: SpecStream
author_url: https://specstream.ai
git_url: https://github.com/Specstreamai/specstream-templates
description: The live web data engine. Ask in plain words and get every match on the live web in structured rows, with the source URL and read time on every value. Each list is priced first and runs only on the person's approval.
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
import time

FINISHED = {"completed", "partial", "failed", "canceled", "expired"}


class Tools:
    class Valves(BaseModel):
        api_key: str = Field(default="", description="SpecStream API key (starts with ss_live_). Create one under Agents & API at specstream.ai.", json_schema_extra={"input": {"type": "password"}})
        max_price_usd: float = Field(default=5.0, description="The most any one list may cost, in dollars. A quote above it never runs.")
        wait_seconds: int = Field(default=120, description="How long to wait for rows after a list starts. It keeps running after that.")

    def __init__(self):
        self.valves = self.Valves()
        self.citation = False
        self._quotes: dict[str, dict] = {}

    async def quote_list(self, request: str, rows: int = 25, __event_emitter__: Any = None) -> str:
        """
        Read a request for a list of things in plain words and price it. Nothing runs and nothing is charged.
        Show the person the reading and the maximum price, then call start_list only after they say yes.

        :param request: What every row is and what to bring back, in the person's words.
        :param rows: How many rows to ask for.
        """
        try:
            await _status(__event_emitter__, "Reading the request")
            reading = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/parse", {"q": request, "locale": "en-US"})
            if reading.get("status") != "runnable" or not reading.get("ast_hash"):
                await _status(__event_emitter__, "Needs a clearer request", True)
                return json.dumps({"status": "needs_a_clearer_request", "read_as": reading.get("read_back") or request, "note": reading.get("notice")})
            quote = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/capacity/quotes",
                                            {"ast_hash": reading["ast_hash"], "operation": "find", "requested_units": max(1, int(rows))})
            self._quotes[quote["quote_id"]] = quote
            await _status(__event_emitter__, "Priced", True)
            return json.dumps({
                "status": "quoted",
                "read_as": reading.get("read_back") or reading.get("canonical_sentence"),
                "rows_asked_for": rows,
                "most_it_can_cost_usd": round(int(quote["maximum_cents"]) / 100, 2),
                "within_your_cap": int(quote["maximum_cents"]) <= int(self.valves.max_price_usd * 100),
                "quote_id": quote["quote_id"],
                "next_step": "Ask the person to approve this maximum, then call start_list with quote_id.",
            })
        except (RuntimeError, KeyError) as exc:
            await _status(__event_emitter__, "Could not price the list", True)
            return json.dumps({"error": str(exc)})

    async def start_list(self, quote_id: str, __event_emitter__: Any = None, __event_call__: Any = None) -> str:
        """
        Start a list the person approved, then return its rows with the page behind each value.

        :param quote_id: The quote_id from quote_list.
        """
        quote = self._quotes.get(quote_id)
        if not quote:
            return json.dumps({"error": "Unknown quote_id. Call quote_list first."})
        maximum = int(quote["maximum_cents"])
        if maximum > int(self.valves.max_price_usd * 100):
            return json.dumps({"status": "not_started", "message": f"The maximum ${maximum / 100:.2f} is above the cap in Valves. Nothing ran."})
        if __event_call__:
            ok = await __event_call__({"type": "confirmation", "data": {"title": "Start this list?",
                                       "message": f"SpecStream will read the live web for this list. It can cost at most ${maximum / 100:.2f}, and you pay only for delivered rows."}})
            if not ok:
                return json.dumps({"status": "not_started", "message": "The person did not approve. Nothing ran."})
        try:
            started = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/capacity/executions", {
                "quote_id": quote_id, "quote_hash": quote["quote_hash"], "confirm_max_cents": maximum, "idempotency_key": f"owui-{quote_id}"})
            find_id = started.get("find_id")
            path = f"/v1/finds/{find_id}/rows?limit=50"
            deadline = time.monotonic() + max(0, self.valves.wait_seconds)
            page = await asyncio.to_thread(_call, self.valves.api_key, "GET", path)
            while page.get("status") not in FINISHED and time.monotonic() < deadline:
                await _status(__event_emitter__, f"Reading the web: {page.get('accepted_count', 0)} rows so far")
                await asyncio.sleep(5)
                page = await asyncio.to_thread(_call, self.valves.api_key, "GET", path)
            rows = []
            for record in page.get("rows") or []:
                values, pages = {}, {}
                for cell in record.get("cells") or []:
                    label = str(cell.get("label") or cell.get("column_id") or "")
                    values[label] = cell.get("display") if cell.get("display") is not None else cell.get("value")
                    src = (cell.get("provenance") or {}).get("source_url")
                    if src:
                        pages[label] = src
                rows.append({"values": values, "pages": pages})
            await _status(__event_emitter__, f"{len(rows)} rows", True)
            return json.dumps({"find_id": find_id, "status": page.get("status"), "rows": rows,
                               "open_in_workspace": f"https://specstream.ai/workspace/collections/{find_id}"}, ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "List failed", True)
            return json.dumps({"error": str(exc)})
