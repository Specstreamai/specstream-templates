"""
title: SpecStream DORA Vendor Check
author: SpecStream
author_url: https://specstream.ai
git_url: https://github.com/Specstreamai/specstream-templates
description: The live web data engine. Get any vendor's subprocessors as DORA Register of Information rows with LEIs, read its published subprocessor list, and get a cited research report on its ICT third parties.
required_open_webui_version: 0.6.31
version: 1.1.0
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
            "User-Agent": "specstream-open-webui-community/1.1.0",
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
        api_key: str = Field(default="", description="SpecStream API key (starts with ss_live_). Create one under Agents & API at specstream.ai.", json_schema_extra={"input": {"type": "password"}})
        report_depth: str = Field(default="quick", description="quick ($0.10), standard ($0.30) or deep ($1.00) per report.")
        wait_seconds: int = Field(default=300, description="How long to wait for a report.")

    def __init__(self):
        self.valves = self.Valves()
        self.citation = False

    async def dora_register_rows(self, vendor_domain: str, __event_emitter__: Any = None) -> str:
        """
        Get one ICT vendor's subprocessors as DORA Register of Information rows (EU 2024/2956, templates
        B_05.01 and B_05.02): each subprocessor with its LEI, country, service scope and source page, plus the
        vendor's legal name, LEI and ultimate parent LEI from GLEIF.

        :param vendor_domain: The vendor's website domain, for example stripe.com.
        """
        domain = vendor_domain.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").split("/")[0]
        try:
            await _status(__event_emitter__, f"Reading the DORA register rows for {domain}")
            data = await asyncio.to_thread(_call, self.valves.api_key, "GET",
                                           "/v1/data/dora/subprocessors?" + urllib.parse.urlencode({"domain": domain}))
            rows = data.get("rows") or []
            for row in rows:
                await _cite(__event_emitter__, row.get("source_url"), f"{row.get('subprocessor_name')} ({domain})",
                            row.get("service_scope") or "")
            await _status(__event_emitter__, f"{len(rows)} subprocessors found", True)
            return json.dumps({k: data.get(k) for k in ("regulation", "templates", "provider", "subprocessors_count", "columns", "rows")},
                              ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "Lookup failed", True)
            return json.dumps({"error": str(exc)})

    async def read_subprocessor_list(self, url: str, __event_emitter__: Any = None) -> str:
        """
        Read a vendor's published subprocessor or service provider page live and return its text and links.

        :param url: The address of the vendor's subprocessor page.
        """
        try:
            await _status(__event_emitter__, "Reading the subprocessor page")
            data = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/extract",
                                           {"urls": [url], "format": "markdown", "include": ["links"]})
            r = (data.get("results") or [{}])[0]
            await _cite(__event_emitter__, r.get("url"), r.get("title"), (r.get("text") or "")[:500])
            await _status(__event_emitter__, "Page read", True)
            return json.dumps({k: r.get(k) for k in ("url", "status", "title", "modified", "read_from", "captured_at", "text", "links")}, ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "Read failed", True)
            return json.dumps({"error": str(exc)})

    async def vendor_dora_report(self, vendor: str, __event_emitter__: Any = None) -> str:
        """
        Write a cited report on one ICT vendor for a DORA register: its subprocessors and their countries,
        where it hosts data, its certifications, and recent incidents. Each cited sentence names its page.

        :param vendor: The vendor's name or domain.
        """
        question = (f"For the DORA register of information (EU 2022/2554): list {vendor}'s current subprocessors with "
                    "their service and country, where it stores and processes customer data, its security certifications "
                    "(ISO 27001, SOC 2), and any outage or security incident reported in the last 12 months.")
        try:
            await _status(__event_emitter__, "Starting the report")
            started = await asyncio.to_thread(_call, self.valves.api_key, "POST", "/v1/research",
                                              {"input": question, "depth": self.valves.report_depth})
            rid = started.get("id")
            waited = 0
            report = started
            while report.get("status") not in ("completed", "failed", "canceled") and waited < self.valves.wait_seconds:
                await asyncio.sleep(10)
                waited += 10
                await _status(__event_emitter__, f"Researching {vendor} ({waited}s)")
                report = await asyncio.to_thread(_call, self.valves.api_key, "GET", f"/v1/research/{rid}")
            body = report.get("report") or {}
            for c in body.get("citations") or []:
                await _cite(__event_emitter__, c.get("url"), c.get("title"), c.get("excerpt"))
            await _status(__event_emitter__, "Report ready" if report.get("status") == "completed" else "Still running", True)
            return json.dumps({"id": rid, "status": report.get("status"), "report": body.get("content"),
                               "sources": [s.get("url") for s in body.get("sources") or []]}, ensure_ascii=False)
        except RuntimeError as exc:
            await _status(__event_emitter__, "Report failed", True)
            return json.dumps({"error": str(exc)})
