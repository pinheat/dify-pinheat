"""The few PinHeat REST calls the tools need: https://pinheat.com/docs/api"""

from __future__ import annotations

from typing import Any

import httpx

BASE_URL = "https://pinheat.com"


class PinHeatError(Exception):
    """PinHeat refused the request. The message is the API's own sentence."""


def request(client: httpx.Client, method: str, path: str, *, api_key: str | None = None, json: Any = None) -> dict:
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        r = client.request(method, f"{BASE_URL}{path}", headers=headers, json=json)
    except httpx.HTTPError as e:
        raise PinHeatError(f"Couldn't reach PinHeat: {e}") from e
    try:
        body = r.json()
    except ValueError:
        body = None
    if r.is_success and isinstance(body, dict):
        return body
    message = body.get("error") if isinstance(body, dict) else None
    raise PinHeatError(message or f"PinHeat answered HTTP {r.status_code}.")


def summary(scan: dict) -> dict:
    """A scan as an agent wants it: the numbers, who wins instead, and the ranks as rows."""
    n, points, m, place = scan["n"], scan["points"], scan["metrics"], scan["place"]

    def cell(p: dict) -> int | str | None:
        return p["rank"] if p["state"] == "done" else p["state"]

    return {
        "id": scan["id"],
        "status": scan["status"],
        "keyword": scan["keyword"],
        "business": {k: place.get(k) for k in ("title", "address", "category", "rating", "votes")},
        "grid": f"{n}x{n}",
        "spacing_km": scan["km"],
        "points": m["total"],
        "answered": m["done"],
        "found": m["found"],
        "in_top_3": m["top3"],
        "top_3_share_pct": _round(m["solv"]),
        "average_rank_where_found": _round(m["arp"]),
        "top_competitors": [
            {"title": r["title"], "points_in_top_3": r["n"], "average_rank": _round(r["avg"])} for r in m["rivals"][:5]
        ],
        # North to south, each row west to east. None = not in the results checked at that point.
        "ranks": [[cell(p) for p in points[i * n : (i + 1) * n]] for i in range(n)],
        "ranked_to": scan.get("depth"),
        "report": f"{BASE_URL}/s/{scan['id']}",
    }


def _round(x: float | None) -> float | None:
    return None if x is None else round(x, 1)
