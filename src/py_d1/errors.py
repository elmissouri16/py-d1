from typing import Any


class D1Error(Exception):
    """Base exception for all D1 client errors."""

    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


class AuthenticationError(D1Error):
    """Raised when Cloudflare API returns a 401/403."""


class NotFoundError(D1Error):
    """Raised when a database or resource is not found (404)."""


class ConflictError(D1Error):
    """Raised on 409 Conflict."""


class QueryError(D1Error):
    """Raised when a D1 query fails."""

    def __init__(
        self,
        message: str,
        code: int | None = None,
        meta: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code)
        self.meta = meta or {}


class ImportFailedError(D1Error):
    """Raised when a D1 import operation fails."""


class ExportError(D1Error):
    """Raised when a D1 export operation fails."""


class APIError(D1Error):
    """Raised for generic Cloudflare API errors (4xx/5xx)."""

    def __init__(
        self,
        message: str,
        code: int | None = None,
        api_errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message, code)
        self.api_errors = api_errors or []
