"""A small client for the ProbeGlass HTTP API.

Only two calls are needed: /api/version, which answers without a key and tells
us the server is ProbeGlass at all, and /api/summary, which carries every
sensor with its status, latency and uptime in one response.
"""

from __future__ import annotations

from typing import Any

import aiohttp

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=15)


class ProbeGlassError(Exception):
    """Base error for the client."""


class ProbeGlassConnectionError(ProbeGlassError):
    """The server could not be reached or did not answer like ProbeGlass."""


class ProbeGlassAuthError(ProbeGlassError):
    """The key was refused."""


class ProbeGlassClient:
    """Talks to one ProbeGlass installation with one API key."""

    def __init__(
        self, session: aiohttp.ClientSession, url: str, api_key: str, verify_ssl: bool = True
    ) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._api_key = api_key
        self._verify_ssl = verify_ssl

    async def _get(self, path: str, authenticated: bool = True) -> Any:
        headers = {"Accept": "application/json"}
        if authenticated:
            headers["X-API-Key"] = self._api_key
        try:
            async with self._session.get(
                f"{self._url}{path}",
                headers=headers,
                timeout=REQUEST_TIMEOUT,
                ssl=None if self._verify_ssl else False,
            ) as resp:
                if resp.status in (401, 403):
                    raise ProbeGlassAuthError(f"the key was refused (HTTP {resp.status})")
                if resp.status != 200:
                    raise ProbeGlassConnectionError(f"{path} answered HTTP {resp.status}")
                try:
                    return await resp.json()
                except (aiohttp.ContentTypeError, ValueError) as err:
                    raise ProbeGlassConnectionError(f"{path} did not answer with JSON") from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise ProbeGlassConnectionError(str(err) or type(err).__name__) from err

    async def version(self) -> dict[str, Any]:
        """Return the server's version, which needs no key."""
        data = await self._get("/api/version", authenticated=False)
        if not isinstance(data, dict) or "version" not in data:
            raise ProbeGlassConnectionError("this does not look like a ProbeGlass server")
        return data

    async def summary(self) -> dict[str, Any]:
        """Return the dashboard summary: header figures and every sensor."""
        data = await self._get("/api/summary")
        if not isinstance(data, dict) or "sensors" not in data:
            raise ProbeGlassConnectionError("the summary came back without sensors")
        return data
