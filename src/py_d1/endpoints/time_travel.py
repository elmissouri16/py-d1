"""Time Travel endpoint for Cloudflare D1 REST API.

Endpoints:
- POST /accounts/{account_id}/d1/database/{id}/time_travel/restore : restore
"""

from __future__ import annotations

from ._base import EndpointsBase


class TimeTravelEndpoints(EndpointsBase):
    """Time travel and restore operations for D1 databases."""

    def restore(
        self,
        account_id: str,
        database_id: str,
        *,
        bookmark: str | None = None,
        timestamp: str | None = None,
    ) -> dict:
        body: dict = {}
        if bookmark is not None:
            body["bookmark"] = bookmark
        if timestamp is not None:
            body["timestamp"] = timestamp
        return self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/time_travel/restore",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    async def arestore(
        self,
        account_id: str,
        database_id: str,
        *,
        bookmark: str | None = None,
        timestamp: str | None = None,
    ) -> dict:
        body: dict = {}
        if bookmark is not None:
            body["bookmark"] = bookmark
        if timestamp is not None:
            body["timestamp"] = timestamp
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/time_travel/restore",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )
