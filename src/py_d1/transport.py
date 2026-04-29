from __future__ import annotations

from typing import Any

import httpx

from .errors import APIError, AuthenticationError, ConflictError, NotFoundError
from .models import CloudflareError


class Transport:
    """HTTP transport layer for the Cloudflare API.

    Handles authentication, base URL construction, JSON encoding,
    and error unwrapping from Cloudflare's response envelope.
    """

    BASE_URL = "https://api.cloudflare.com/client/v4"

    def __init__(
        self,
        token: str,
        timeout: float = 30.0,
    ) -> None:
        self._token = token
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        self._client = httpx.Client(
            base_url=self.BASE_URL,
            headers=headers,
            timeout=timeout,
        )
        self._async_client: httpx.AsyncClient | None = None

    def _get_async_client(self) -> httpx.AsyncClient:
        if self._async_client is None or self._async_client.is_closed:
            headers = {
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            }
            self._async_client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers=headers,
                timeout=self._client.timeout,
            )
        return self._async_client

    def _build_path(self, path_template: str, **kwargs: str) -> str:
        return path_template.format(**kwargs)

    def _check_response(self, response: httpx.Response) -> None:
        """Check for HTTP-level errors and unwrap Cloudflare envelope errors."""
        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            return

        if isinstance(data, dict) and data.get("success") is False:
            errors = [
                CloudflareError(**e) if isinstance(e, dict) else e
                for e in data.get("errors", [])
            ]
            msg = "; ".join(
                f"[{e.code}] {e.message}" if isinstance(e, CloudflareError) else str(e)
                for e in errors
            )
            status = response.status_code
            if status == 401 or status == 403:
                raise AuthenticationError(msg, code=status)
            if status == 404:
                raise NotFoundError(msg, code=status)
            if status == 409:
                raise ConflictError(msg, code=status)
            raise APIError(msg, code=status)

        if data is None and response.status_code >= 400:
            response.raise_for_status()

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        self._check_response(response)
        response.raise_for_status()
        return response.json()

    def request(
        self,
        method: str,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        path = self._build_path(path_template, **(path_kwargs or {}))
        response = self._client.request(
            method=method,
            url=path,
            json=json,
            params=params,
            files=files,
        )
        return self._handle_response(response)

    async def arequest(
        self,
        method: str,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        path = self._build_path(path_template, **(path_kwargs or {}))
        client = self._get_async_client()
        response = await client.request(
            method=method,
            url=path,
            json=json,
            params=params,
            files=files,
        )
        return self._handle_response(response)

    def get(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.request(
            "GET", path_template, path_kwargs=path_kwargs, params=params
        )

    async def aget(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self.arequest(
            "GET", path_template, path_kwargs=path_kwargs, params=params
        )

    def post(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.request(
            "POST",
            path_template,
            path_kwargs=path_kwargs,
            json=json,
            params=params,
        )

    async def apost(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self.arequest(
            "POST",
            path_template,
            path_kwargs=path_kwargs,
            json=json,
            params=params,
        )

    def put(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.request(
            "PUT", path_template, path_kwargs=path_kwargs, json=json
        )

    async def aput(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self.arequest(
            "PUT", path_template, path_kwargs=path_kwargs, json=json
        )

    def patch(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.request(
            "PATCH", path_template, path_kwargs=path_kwargs, json=json
        )

    async def apatch(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self.arequest(
            "PATCH", path_template, path_kwargs=path_kwargs, json=json
        )

    def delete(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return self.request("DELETE", path_template, path_kwargs=path_kwargs)

    async def adelete(
        self,
        path_template: str,
        path_kwargs: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return await self.arequest("DELETE", path_template, path_kwargs=path_kwargs)

    def close(self) -> None:
        self._client.close()
        if self._async_client and not self._async_client.is_closed:
            self._async_client.close()

    async def aclose(self) -> None:
        if self._async_client and not self._async_client.is_closed:
            await self._async_client.aclose()

    def __enter__(self) -> Transport:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    async def __aenter__(self) -> Transport:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()
