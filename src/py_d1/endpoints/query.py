"""Query endpoints for Cloudflare D1 REST API.

Endpoints:
- POST /accounts/{account_id}/d1/database/{id}/query : query (single or batch)
- POST /accounts/{account_id}/d1/database/{id}/raw   : raw query
"""

from __future__ import annotations

from typing import Any

from ._base import EndpointsBase


class QueryEndpoints(EndpointsBase):
    """SQL query operations for D1 databases."""

    def query(
        self,
        account_id: str,
        database_id: str,
        *,
        sql: str,
        params: list[str] | None = None,
    ) -> dict:
        body: dict = {"sql": sql}
        if params is not None:
            body["params"] = params
        return self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/query",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    async def aquery(
        self,
        account_id: str,
        database_id: str,
        *,
        sql: str,
        params: list[str] | None = None,
    ) -> dict:
        body: dict = {"sql": sql}
        if params is not None:
            body["params"] = params
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/query",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    def raw(
        self,
        account_id: str,
        database_id: str,
        *,
        sql: str,
        params: list[str] | None = None,
    ) -> dict:
        body: dict = {"sql": sql}
        if params is not None:
            body["params"] = params
        return self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/raw",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    async def araw(
        self,
        account_id: str,
        database_id: str,
        *,
        sql: str,
        params: list[str] | None = None,
    ) -> dict:
        body: dict = {"sql": sql}
        if params is not None:
            body["params"] = params
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/raw",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    def batch(
        self,
        account_id: str,
        database_id: str,
        *,
        statements: list[dict[str, Any]],
    ) -> dict:
        return self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/query",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"batch": statements},
        )

    async def abatch(
        self,
        account_id: str,
        database_id: str,
        *,
        statements: list[dict[str, Any]],
    ) -> dict:
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/query",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"batch": statements},
        )

    def batch_raw(
        self,
        account_id: str,
        database_id: str,
        *,
        statements: list[dict[str, Any]],
    ) -> dict:
        return self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/raw",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"batch": statements},
        )

    async def abatch_raw(
        self,
        account_id: str,
        database_id: str,
        *,
        statements: list[dict[str, Any]],
    ) -> dict:
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/raw",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"batch": statements},
        )
