"""Rank scan: find the business, start a geo-grid scan and wait for its results."""

import re
import time
from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._api import PinHeatError, request, summary

MAX_WAIT = 300.0  # seconds; after that the tool returns what it has, with the scan id
POLL = 5.0


class RankScanTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        key = str(self.runtime.credentials.get("api_key") or "").strip()
        business = str(tool_parameters.get("business") or "").strip()
        keyword = str(tool_parameters.get("keyword") or "").strip()
        country = str(tool_parameters.get("country") or "US").strip().upper()
        cid = str(tool_parameters.get("cid") or "").strip()
        grid = int(tool_parameters.get("grid") or 5)
        spacing = float(tool_parameters.get("spacing_km") or 1)
        if not re.fullmatch(r"[A-Z]{2}", country):
            raise ValueError("Country must be a two-letter code, for example US.")

        with httpx.Client(timeout=90) as client:
            found = request(client, "POST", "/api/v1/places", api_key=key, json={"query": business, "country": country})[
                "places"
            ]
            if not found:
                raise ValueError("No such business on Google Maps. Check the name, city and country.")
            picked = [p for p in found if p["cid"] == cid] if cid else found
            if len(picked) != 1:
                matches = [{k: p.get(k) for k in ("cid", "title", "address", "category")} for p in found]
                yield self.create_text_message(
                    "Several businesses match. Nothing was spent. Call again with the cid of the right one:\n"
                    + "\n".join(f"- {m['cid']}: {m['title']}, {m['address']}" for m in matches)
                )
                yield self.create_json_message({"needs_cid": True, "matches": matches})
                return
            started = request(
                client,
                "POST",
                "/api/v1/scans",
                api_key=key,
                json={
                    "place": picked[0],
                    "keyword": keyword,
                    "grid": grid,
                    "spacing_km": int(spacing) if spacing.is_integer() else spacing,
                },
            )
            scan = wait(client, started["id"])

        result = {**summary(scan), "points_spent": started["cost"]}
        yield self.create_text_message(describe(result))
        yield self.create_json_message(result)


def wait(client: httpx.Client, scan_id: str, max_wait: float = MAX_WAIT, poll: float = POLL) -> dict:
    """Polls until the scan is done or max_wait is over. The points are spent, so one failed poll isn't fatal."""
    end = time.monotonic() + max_wait
    while True:
        try:
            scan = request(client, "GET", f"/api/v1/scans/{scan_id}")
            if scan["status"] == "done" or time.monotonic() >= end:
                return scan
        except PinHeatError as e:
            if time.monotonic() >= end:
                raise PinHeatError(f"Scan {scan_id} started, but its results couldn't be read yet: {e}") from e
        time.sleep(poll)


def describe(s: dict) -> str:
    """The scan in a few lines a model or a person can read."""
    lines = [
        f"{s['business']['title']} for \"{s['keyword']}\": {s['grid']} grid, {s['spacing_km']} km apart.",
        f"Found at {s['found']} of {s['points']} points, top 3 at {s['in_top_3']} ({s['top_3_share_pct']}%), "
        f"average rank where found {s['average_rank_where_found']}.",
    ]
    if s["status"] != "done":
        lines.append(f"Still running: {s['answered']} of {s['points']} points answered. Read it later with Get scan.")
    if s["top_competitors"]:
        lines.append("Winning instead: " + "; ".join(f"{c['title']} (top 3 at {c['points_in_top_3']})" for c in s["top_competitors"]))
    lines.append("Ranks, north to south (- = not found): " + " / ".join(
        " ".join("-" if r is None else str(r) for r in row) for row in s["ranks"]
    ))
    lines.append(f"Report: {s['report']}")
    return "\n".join(lines)
