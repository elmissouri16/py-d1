"""Cloudflare D1 Python Client.

A comprehensive Python client for the Cloudflare D1 REST API.
Provides sync and async methods for all D1 operations:

- Database CRUD (list, get, create, update, patch, delete)
- SQL query execution (query, raw, batch)
- Database import/export (with polling)
- Time travel restore

Usage:
    from py_d1 import D1Client

    client = D1Client(
        token="your-api-token",
        account_id="your-account-id",
        database_id="your-database-id",
    )

    # Query
    result = client.query("SELECT * FROM users WHERE id = ?", ["1"])
    for row in result["result"][0]["results"]:
        print(row)

    # Async
    async with D1Client(...) as client:
        result = await client.aquery("SELECT * FROM users")
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

from .endpoints.databases import DatabaseEndpoints
from .endpoints.import_export import ImportExportEndpoints
from .endpoints.query import QueryEndpoints
from .endpoints.time_travel import TimeTravelEndpoints
from .errors import (
    APIError,
    AuthenticationError,
    ConflictError,
    D1Error,
    ImportFailedError,
    NotFoundError,
)
from .transport import Transport

load_dotenv()


class D1Client:
    """Client for the Cloudflare D1 REST API.

    Args:
        token: Cloudflare API token with D1 read/write permissions.
        account_id: Cloudflare account ID.
        database_id: Default D1 database ID. Can be overridden per-call.
        timeout: HTTP request timeout in seconds.
    """

    def __init__(
        self,
        *,
        token: str | None = None,
        account_id: str | None = None,
        database_id: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        token = token or os.environ.get("CLOUDFLARE_API_TOKEN", "")
        account_id = account_id or os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
        database_id = database_id or os.environ.get("D1_DATABASE_ID", "")

        if not token:
            raise AuthenticationError(
                "API token is required. Set CLOUDFLARE_API_TOKEN env var "
                "or pass token= to D1Client()."
            )

        self._token = token
        self._account_id = account_id
        self._database_id = database_id
        self._transport = Transport(token=token, timeout=timeout)

        self.databases = DatabaseEndpoints(self._transport)
        self.query_endpoint = QueryEndpoints(self._transport)
        self.import_export = ImportExportEndpoints(self._transport)
        self.time_travel = TimeTravelEndpoints(self._transport)

    @property
    def account_id(self) -> str:
        return self._account_id

    @property
    def database_id(self) -> str:
        return self._database_id

    # -- Database CRUD --

    def list_databases(
        self,
        account_id: str | None = None,
        *,
        name: str | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> dict[str, Any]:
        return self.databases.list(
            account_id=account_id or self._account_id,
            name=name,
            page=page,
            per_page=per_page,
        )

    async def alist_databases(
        self,
        account_id: str | None = None,
        *,
        name: str | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> dict[str, Any]:
        return await self.databases.alist(
            account_id=account_id or self._account_id,
            name=name,
            page=page,
            per_page=per_page,
        )

    def get_database(
        self,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.databases.get(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
        )

    async def aget_database(
        self,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.databases.aget(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
        )

    def create_database(
        self,
        name: str,
        *,
        account_id: str | None = None,
        jurisdiction: str | None = None,
        primary_location_hint: str | None = None,
    ) -> dict[str, Any]:
        return self.databases.create(
            account_id=account_id or self._account_id,
            name=name,
            jurisdiction=jurisdiction,
            primary_location_hint=primary_location_hint,
        )

    async def acreate_database(
        self,
        name: str,
        *,
        account_id: str | None = None,
        jurisdiction: str | None = None,
        primary_location_hint: str | None = None,
    ) -> dict[str, Any]:
        return await self.databases.acreate(
            account_id=account_id or self._account_id,
            name=name,
            jurisdiction=jurisdiction,
            primary_location_hint=primary_location_hint,
        )

    def update_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        read_replication_mode: str | None = None,
    ) -> dict[str, Any]:
        return self.databases.update(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            read_replication_mode=read_replication_mode,
        )

    async def aupdate_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        read_replication_mode: str | None = None,
    ) -> dict[str, Any]:
        return await self.databases.aupdate(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            read_replication_mode=read_replication_mode,
        )

    def patch_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        read_replication_mode: str | None = None,
    ) -> dict[str, Any]:
        return self.databases.patch(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            read_replication_mode=read_replication_mode,
        )

    async def apatch_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        read_replication_mode: str | None = None,
    ) -> dict[str, Any]:
        return await self.databases.apatch(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            read_replication_mode=read_replication_mode,
        )

    def delete_database(
        self,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.databases.delete(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
        )

    async def adelete_database(
        self,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.databases.adelete(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
        )

    # -- Query --

    def query(
        self,
        sql: str,
        params: list[str] | None = None,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.query_endpoint.query(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            sql=sql,
            params=params,
        )

    async def aquery(
        self,
        sql: str,
        params: list[str] | None = None,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.query_endpoint.aquery(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            sql=sql,
            params=params,
        )

    def raw(
        self,
        sql: str,
        params: list[str] | None = None,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.query_endpoint.raw(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            sql=sql,
            params=params,
        )

    async def araw(
        self,
        sql: str,
        params: list[str] | None = None,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.query_endpoint.araw(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            sql=sql,
            params=params,
        )

    def batch(
        self,
        statements: list[dict[str, Any]],
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.query_endpoint.batch(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            statements=statements,
        )

    async def abatch(
        self,
        statements: list[dict[str, Any]],
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.query_endpoint.abatch(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            statements=statements,
        )

    def batch_raw(
        self,
        statements: list[dict[str, Any]],
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return self.query_endpoint.batch_raw(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            statements=statements,
        )

    async def abatch_raw(
        self,
        statements: list[dict[str, Any]],
        *,
        database_id: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        return await self.query_endpoint.abatch_raw(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            statements=statements,
        )

    # -- Import/Export --

    def export_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        no_data: bool | None = None,
        no_schema: bool | None = None,
        tables: list[str] | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        return self.import_export.export(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            no_data=no_data,
            no_schema=no_schema,
            tables=tables,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aexport_database(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        no_data: bool | None = None,
        no_schema: bool | None = None,
        tables: list[str] | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        return await self.import_export.aexport(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            no_data=no_data,
            no_schema=no_schema,
            tables=tables,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    def import_file(
        self,
        file_path: str,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        return self.import_export.import_file(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            file_path=file_path,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aimport_file(
        self,
        file_path: str,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        return await self.import_export.aimport_file(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            file_path=file_path,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    def import_sql(
        self,
        sql_content: str | bytes,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        filename: str = "import.sql",
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        if isinstance(sql_content, str):
            content = sql_content.encode("utf-8")
        else:
            content = sql_content
        return self.import_export.import_bytes(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            content=content,
            filename=filename,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aimport_sql(
        self,
        sql_content: str | bytes,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        filename: str = "import.sql",
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict[str, Any]:
        if isinstance(sql_content, str):
            content = sql_content.encode("utf-8")
        else:
            content = sql_content
        return await self.import_export.aimport_bytes(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            content=content,
            filename=filename,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    # -- Time Travel --

    def restore(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        bookmark: str | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        return self.time_travel.restore(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            bookmark=bookmark,
            timestamp=timestamp,
        )

    async def arestore(
        self,
        *,
        database_id: str | None = None,
        account_id: str | None = None,
        bookmark: str | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        return await self.time_travel.arestore(
            account_id=account_id or self._account_id,
            database_id=database_id or self._database_id,
            bookmark=bookmark,
            timestamp=timestamp,
        )

    def close(self) -> None:
        self._transport.close()

    async def aclose(self) -> None:
        await self._transport.aclose()

    def __enter__(self) -> D1Client:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    async def __aenter__(self) -> D1Client:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()


__all__ = [
    "D1Client",
    "D1Error",
    "APIError",
    "AuthenticationError",
    "NotFoundError",
    "ConflictError",
    "ImportFailedError",
]
