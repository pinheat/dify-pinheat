"""Offline checks with a stand-in PinHeat API, plus one free live read. Run: pytest tests"""

import json
import os
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402

import provider.pinheat as provider_mod  # noqa: E402
import tools.get_scan as get_mod  # noqa: E402
import tools.rank_scan as scan_mod  # noqa: E402
from tools._api import PinHeatError  # noqa: E402

PLACE = {"cid": "111", "title": "Franklin Barbecue", "address": "900 E 11th St, Austin", "category": "BBQ"}
OTHER = {"cid": "222", "title": "Franklin Barbecue Truck", "address": "Austin", "category": "BBQ"}


def scan(status="done"):
    pts = [{"state": "done", "rank": r} for r in [1, 2, None, 4, 1, 3, 2, 1, 5]]
    return {
        "id": "0c9127aaaa7c5dc9", "status": status, "keyword": "bbq", "n": 3, "km": 1, "depth": 20,
        "place": {"title": "Franklin Barbecue", "address": "Austin", "category": "BBQ", "rating": 4.7, "votes": 7426},
        "points": pts,
        "metrics": {"total": 9, "done": 9, "found": 8, "top3": 6, "solv": 66.666, "arp": 2.375,
                    "rivals": [{"title": "Terry Black's", "n": 7, "avg": 2.28}]},
    }


@pytest.fixture
def api(monkeypatch):
    """Records each call; answers like pinheat.com/api/v1."""
    seen = {"calls": [], "places": [PLACE], "polls": 0}

    def handler(req: httpx.Request):
        seen["calls"].append((req.method, req.url.path, req.headers.get("authorization"), req.content and json.loads(req.content)))
        if req.headers.get("authorization") == "Bearer bad":
            return httpx.Response(401, json={"error": "That API key is not valid."})
        if req.url.path == "/api/v1/account":
            return httpx.Response(200, json={"points": 13})
        if req.url.path == "/api/v1/places":
            return httpx.Response(200, json={"places": seen["places"]})
        if req.url.path == "/api/v1/scans":
            return httpx.Response(201, json={"id": "0c9127aaaa7c5dc9", "cost": 9})
        seen["polls"] += 1
        return httpx.Response(200, json=scan("done" if seen["polls"] > 1 else "running"))

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(scan_mod, "POLL", 0)
    monkeypatch.setattr(scan_mod.time, "sleep", lambda s: None)
    return seen


def run(tool_cls, key="ph_live_test", **params):
    return list(tool_cls.from_credentials({"api_key": key}).invoke(params))


def test_scan_finds_starts_and_waits(api):
    out = run(scan_mod.RankScanTool, business="Franklin Barbecue Austin", keyword="bbq", country="us", grid="3", spacing_km="0.5")
    data = out[1].message.json_object
    assert data["points_spent"] == 9 and data["in_top_3"] == 6 and data["ranks"][0] == [1, 2, None]
    assert api["calls"][0][1:] == ("/api/v1/places", "Bearer ph_live_test", {"query": "Franklin Barbecue Austin", "country": "US"})
    assert api["calls"][1][3] == {"place": PLACE, "keyword": "bbq", "grid": 3, "spacing_km": 0.5}
    assert api["polls"] == 2  # waited past "running"
    text = out[0].message.text
    assert "top 3 at 6" in text and "Terry Black's" in text and "1 2 -" in text and "pinheat.com/s/0c9127aaaa7c5dc9" in text


def test_whole_km_sent_as_int(api):
    run(scan_mod.RankScanTool, business="Franklin Barbecue Austin", keyword="bbq", grid="5", spacing_km="1")
    assert api["calls"][1][3]["spacing_km"] == 1 and api["calls"][1][3]["grid"] == 5


def test_several_matches_spend_nothing(api):
    api["places"] = [PLACE, OTHER]
    out = run(scan_mod.RankScanTool, business="Franklin Barbecue", keyword="bbq")
    assert out[1].message.json_object["needs_cid"] and "222" in out[0].message.text
    assert [c[1] for c in api["calls"]] == ["/api/v1/places"]


def test_cid_picks_one(api):
    api["places"] = [PLACE, OTHER]
    run(scan_mod.RankScanTool, business="Franklin Barbecue", keyword="bbq", cid="222")
    assert api["calls"][1][3]["place"] == OTHER


def test_no_match_and_bad_country(api):
    api["places"] = []
    with pytest.raises(Exception, match="No such business"):
        run(scan_mod.RankScanTool, business="Nope", keyword="bbq")
    with pytest.raises(Exception, match="two-letter"):
        run(scan_mod.RankScanTool, business="Nope", keyword="bbq", country="USA")


def test_api_sentence_comes_through(api):
    with pytest.raises(PinHeatError, match="That API key is not valid."):
        run(scan_mod.RankScanTool, key="bad", business="Franklin Barbecue Austin", keyword="bbq")


def test_get_scan_takes_id_or_link(api):
    out = run(get_mod.GetScanTool, scan_id="https://pinheat.com/s/0C9127AAAA7C5DC9/")
    assert out[1].message.json_object["id"] == "0c9127aaaa7c5dc9"
    with pytest.raises(Exception, match="16 hex"):
        run(get_mod.GetScanTool, scan_id="nope")


def test_provider_validates_key(api):
    provider_mod.PinHeatProvider()._validate_credentials({"api_key": "ph_live_test"})
    with pytest.raises(ToolProviderCredentialValidationError, match="not valid"):
        provider_mod.PinHeatProvider()._validate_credentials({"api_key": "bad"})


@pytest.mark.skipif(not os.getenv("LIVE"), reason="set LIVE=1 to read a real scan (free)")
def test_live_get_scan():
    out = list(get_mod.GetScanTool.from_credentials({}).invoke({"scan_id": "0c9127aaaa7c5dc9"}))
    print(out[0].message.text)
    assert out[1].message.json_object["status"] == "done"
