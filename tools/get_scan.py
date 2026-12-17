"""Get scan: read a PinHeat scan by its id. Free; the scan endpoint needs no key."""

import re
from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._api import request, summary
from tools.rank_scan import describe


class GetScanTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        scan_id = str(tool_parameters.get("scan_id") or "").strip().lower()
        scan_id = scan_id.rstrip("/").rsplit("/", 1)[-1]  # a pinheat.com/s/<id> link works too
        if not re.fullmatch(r"[a-f0-9]{16}", scan_id):
            raise ValueError("A scan id is 16 hex characters, the last part of a pinheat.com/s/ link.")
        with httpx.Client(timeout=30) as client:
            result = summary(request(client, "GET", f"/api/v1/scans/{scan_id}"))
        yield self.create_text_message(describe(result))
        yield self.create_json_message(result)
