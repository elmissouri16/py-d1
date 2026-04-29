"""Database CRUD endpoints for Cloudflare D1 REST API.

Endpoints:
- GET  /accounts/{account_id}/d1/database           : list databases
- GET  /accounts/{account_id}/d1/database/{id}       : get database
- POST /accounts/{account_id}/d1/database           : create database
- PUT  /accounts/{account_id}/d1/database/{id}       : update database
- PATCH /accounts/{account_id}/d1/database/{id}      : partially update database
- DELETE /accounts/{account_id}/d1/database/{id}     : delete database
"""

from __future__ import annotations

from ._base import EndpointsBase


class DatabaseEndpoints(EndpointsBase):
    """CRUD operations for D1 databases."""

    def list(
        self,
        account_id: str,
        *,
        name: str | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> dict:
        params = {}
        if name is not None:
            params["name"] = name
        if page is not None:
            params["page"] = page
        if per_page is not None:
            params["per_page"] = per_page
        return self._transport.get(
            "/accounts/{account_id}/d1/database",
            path_kwargs={"account_id": account_id},
            params=params or None,
        )

    async def alist(
        self,
        account_id: str,
        *,
        name: str | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> dict:
        params = {}
        if name is not None:
            params["name"] = name
        if page is not None:
            params["page"] = page
        if per_page is not None:
            params["per_page"] = per_page
        return await self._transport.aget(
            "/accounts/{account_id}/d1/database",
            path_kwargs={"account_id": account_id},
            params=params or None,
        )

    def get(self, account_id: str, database_id: str) -> dict:
        return self._transport.get(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
        )

    async def aget(self, account_id: str, database_id: str) -> dict:
        return await self._transport.aget(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
        )

    def create(
        self,
        account_id: str,
        *,
        name: str,
        jurisdiction: str | None = None,
        primary_location_hint: str | None = None,
    ) -> dict:
        body: dict = {"name": name}
        if jurisdiction is not None:
            body["jurisdiction"] = jurisdiction
        if primary_location_hint is not None:
            body["primary_location_hint"] = primary_location_hint
        return self._transport.post(
            "/accounts/{account_id}/d1/database",
            path_kwargs={"account_id": account_id},
            json=body,
        )

    async def acreate(
        self,
        account_id: str,
        *,
        name: str,
        jurisdiction: str | None = None,
        primary_location_hint: str | None = None,
    ) -> dict:
        body: dict = {"name": name}
        if jurisdiction is not None:
            body["jurisdiction"] = jurisdiction
        if primary_location_hint is not None:
            body["primary_location_hint"] = primary_location_hint
        return await self._transport.apost(
            "/accounts/{account_id}/d1/database",
            path_kwargs={"account_id": account_id},
            json=body,
        )

    def update(
        self,
        account_id: str,
        database_id: str,
        *,
        read_replication_mode: str | None = None,
    ) -> dict:
        body: dict = {}
        if read_replication_mode is not None:
            body["read_replication"] = {"mode": read_replication_mode}
        return self._transport.put(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    async def aupdate(
        self,
        account_id: str,
        database_id: str,
        *,
        read_replication_mode: str | None = None,
    ) -> dict:
        body: dict = {}
        if read_replication_mode is not None:
            body["read_replication"] = {"mode": read_replication_mode}
        return await self._transport.aput(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    def patch(
        self,
        account_id: str,
        database_id: str,
        *,
        read_replication_mode: str | None = None,
    ) -> dict:
        body: dict = {}
        if read_replication_mode is not None:
            body["read_replication"] = {"mode": read_replication_mode}
        return self._transport.patch(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    async def apatch(
        self,
        account_id: str,
        database_id: str,
        *,
        read_replication_mode: str | None = None,
    ) -> dict:
        body: dict = {}
        if read_replication_mode is not None:
            body["read_replication"] = {"mode": read_replication_mode}
        return await self._transport.apatch(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

    def delete(self, account_id: str, database_id: str) -> dict:
        return self._transport.delete(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
        )

    async def adelete(self, account_id: str, database_id: str) -> dict:
        return await self._transport.adelete(
            "/accounts/{account_id}/d1/database/{database_id}",
            path_kwargs={"account_id": account_id, "database_id": database_id},
        )
