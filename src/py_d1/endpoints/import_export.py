"""Import/Export endpoints for Cloudflare D1 REST API.

Endpoints:
- POST /accounts/{account_id}/d1/database/{id}/export : export database (polling)
- POST /.../import : import SQL (init→upload→ingest→poll)
"""

from __future__ import annotations

import hashlib
import mimetypes
import time
from pathlib import Path
from typing import Any

import httpx

from ..errors import ExportError, ImportFailedError
from ._base import EndpointsBase


class ImportExportEndpoints(EndpointsBase):
    """Import and export operations for D1 databases."""

    def export(
        self,
        account_id: str,
        database_id: str,
        *,
        no_data: bool | None = None,
        no_schema: bool | None = None,
        tables: list[str] | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        body: dict[str, Any] = {"output_format": "polling"}
        dump_options: dict[str, Any] = {}
        if no_data is not None:
            dump_options["no_data"] = no_data
        if no_schema is not None:
            dump_options["no_schema"] = no_schema
        if tables is not None:
            dump_options["tables"] = tables
        if dump_options:
            body["dump_options"] = dump_options

        response = self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/export",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

        return self._poll_export(
            account_id=account_id,
            database_id=database_id,
            current_bookmark=response["result"]["at_bookmark"],
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aexport(
        self,
        account_id: str,
        database_id: str,
        *,
        no_data: bool | None = None,
        no_schema: bool | None = None,
        tables: list[str] | None = None,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        body: dict[str, Any] = {"output_format": "polling"}
        dump_options: dict[str, Any] = {}
        if no_data is not None:
            dump_options["no_data"] = no_data
        if no_schema is not None:
            dump_options["no_schema"] = no_schema
        if tables is not None:
            dump_options["tables"] = tables
        if dump_options:
            body["dump_options"] = dump_options

        response = await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/export",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json=body,
        )

        return await self._apoll_export(
            account_id=account_id,
            database_id=database_id,
            current_bookmark=response["result"]["at_bookmark"],
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    def _poll_export(
        self,
        account_id: str,
        database_id: str,
        current_bookmark: str,
        poll_interval: float,
        poll_timeout: float,
    ) -> dict:
        elapsed = 0.0
        while elapsed < poll_timeout:
            response = self._transport.post(
                "/accounts/{account_id}/d1/database/{database_id}/export",
                path_kwargs={"account_id": account_id, "database_id": database_id},
                json={
                    "output_format": "polling",
                    "current_bookmark": current_bookmark,
                },
            )
            result = response.get("result", {})
            status = result.get("status")

            if status == "complete":
                return response
            if status == "error":
                raise ExportError(
                    result.get("error", "Export failed"),
                )

            time.sleep(poll_interval)
            elapsed += poll_interval

        raise ExportError(f"Export timed out after {poll_timeout}s")

    async def _apoll_export(
        self,
        account_id: str,
        database_id: str,
        current_bookmark: str,
        poll_interval: float,
        poll_timeout: float,
    ) -> dict:
        import asyncio

        elapsed = 0.0
        while elapsed < poll_timeout:
            response = await self._transport.apost(
                "/accounts/{account_id}/d1/database/{database_id}/export",
                path_kwargs={"account_id": account_id, "database_id": database_id},
                json={
                    "output_format": "polling",
                    "current_bookmark": current_bookmark,
                },
            )
            result = response.get("result", {})
            status = result.get("status")

            if status == "complete":
                return response
            if status == "error":
                raise ExportError(
                    result.get("error", "Export failed"),
                )

            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        raise ExportError(f"Export timed out after {poll_timeout}s")

    def import_file(
        self,
        account_id: str,
        database_id: str,
        *,
        file_path: str | Path,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        file_path = Path(file_path)
        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "rb") as f:
            content = f.read()

        return self.import_bytes(
            account_id=account_id,
            database_id=database_id,
            content=content,
            filename=file_path.name,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aimport_file(
        self,
        account_id: str,
        database_id: str,
        *,
        file_path: str | Path,
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        import asyncio

        file_path = Path(file_path)
        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        def _read():
            with open(file_path, "rb") as f:
                return f.read()

        content = await asyncio.to_thread(_read)

        return await self._aimport_bytes(
            account_id=account_id,
            database_id=database_id,
            content=content,
            filename=file_path.name,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    def import_bytes(
        self,
        account_id: str,
        database_id: str,
        *,
        content: bytes,
        filename: str = "import.sql",
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        etag = hashlib.md5(content).hexdigest()
        content_type, _ = mimetypes.guess_type(filename)
        if content_type is None:
            content_type = "application/octet-stream"

        # Step 1: init
        init_resp = self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/import",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"action": "init", "etag": etag},
        )

        upload_url = init_resp.get("result", {}).get("upload_url")
        if not upload_url:
            raise ImportFailedError("No upload_url returned from init")

        # Step 2: upload file to R2 presigned URL
        upload_client = httpx.Client(timeout=poll_timeout)
        try:
            up = upload_client.put(
                upload_url,
                content=content,
                headers={"Content-Type": content_type},
            )
            up.raise_for_status()
        except httpx.HTTPError as e:
            raise ImportFailedError(f"Upload to R2 failed: {e}") from e
        finally:
            upload_client.close()

        # Step 3: ingest
        ingest_resp = self._transport.post(
            "/accounts/{account_id}/d1/database/{database_id}/import",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"action": "ingest", "etag": etag, "filename": filename},
        )

        at_bookmark = ingest_resp.get("result", {}).get("at_bookmark")
        if not at_bookmark:
            return ingest_resp

        # Step 4: poll until complete
        return self._poll_import(
            account_id=account_id,
            database_id=database_id,
            current_bookmark=at_bookmark,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def aimport_bytes(
        self,
        account_id: str,
        database_id: str,
        *,
        content: bytes,
        filename: str = "import.sql",
        poll_interval: float = 2.0,
        poll_timeout: float = 600.0,
    ) -> dict:
        return await self._aimport_bytes(
            account_id=account_id,
            database_id=database_id,
            content=content,
            filename=filename,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    async def _aimport_bytes(
        self,
        account_id: str,
        database_id: str,
        *,
        content: bytes,
        filename: str,
        poll_interval: float,
        poll_timeout: float,
    ) -> dict:
        etag = hashlib.md5(content).hexdigest()
        content_type, _ = mimetypes.guess_type(filename)
        if content_type is None:
            content_type = "application/octet-stream"

        # Step 1: init
        init_resp = await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/import",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"action": "init", "etag": etag},
        )

        upload_url = init_resp.get("result", {}).get("upload_url")
        if not upload_url:
            raise ImportFailedError("No upload_url returned from init")

        # Step 2: upload file to R2 presigned URL
        async with httpx.AsyncClient(timeout=poll_timeout) as upload_client:
            try:
                up = await upload_client.put(
                    upload_url,
                    content=content,
                    headers={"Content-Type": content_type},
                )
                up.raise_for_status()
            except httpx.HTTPError as e:
                raise ImportFailedError(f"Upload to R2 failed: {e}") from e

        # Step 3: ingest
        ingest_resp = await self._transport.apost(
            "/accounts/{account_id}/d1/database/{database_id}/import",
            path_kwargs={"account_id": account_id, "database_id": database_id},
            json={"action": "ingest", "etag": etag, "filename": filename},
        )

        at_bookmark = ingest_resp.get("result", {}).get("at_bookmark")
        if not at_bookmark:
            return ingest_resp

        # Step 4: poll until complete
        return await self._apoll_import(
            account_id=account_id,
            database_id=database_id,
            current_bookmark=at_bookmark,
            poll_interval=poll_interval,
            poll_timeout=poll_timeout,
        )

    def _poll_import(
        self,
        account_id: str,
        database_id: str,
        current_bookmark: str,
        poll_interval: float,
        poll_timeout: float,
    ) -> dict:
        elapsed = 0.0
        while elapsed < poll_timeout:
            response = self._transport.post(
                "/accounts/{account_id}/d1/database/{database_id}/import",
                path_kwargs={"account_id": account_id, "database_id": database_id},
                json={
                    "action": "poll",
                    "current_bookmark": current_bookmark,
                },
            )
            result = response.get("result", {})
            status = result.get("status")

            if status == "complete":
                return response
            if status == "error":
                raise ImportFailedError(
                    result.get("error", "Import failed"),
                )

            time.sleep(poll_interval)
            elapsed += poll_interval

        raise ImportFailedError(f"Import timed out after {poll_timeout}s")

    async def _apoll_import(
        self,
        account_id: str,
        database_id: str,
        current_bookmark: str,
        poll_interval: float,
        poll_timeout: float,
    ) -> dict:
        import asyncio

        elapsed = 0.0
        while elapsed < poll_timeout:
            response = await self._transport.apost(
                "/accounts/{account_id}/d1/database/{database_id}/import",
                path_kwargs={"account_id": account_id, "database_id": database_id},
                json={
                    "action": "poll",
                    "current_bookmark": current_bookmark,
                },
            )
            result = response.get("result", {})
            status = result.get("status")

            if status == "complete":
                return response
            if status == "error":
                raise ImportFailedError(
                    result.get("error", "Import failed"),
                )

            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        raise ImportFailedError(f"Import timed out after {poll_timeout}s")
