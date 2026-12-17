from typing import Any

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools._api import PinHeatError, request


class PinHeatProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Runs when the key is saved. Reads the account, so it spends no points."""
        api_key = str(credentials.get("api_key") or "").strip()
        try:
            with httpx.Client(timeout=20) as client:
                request(client, "GET", "/api/v1/account", api_key=api_key)
        except PinHeatError as e:
            raise ToolProviderCredentialValidationError(str(e)) from e
