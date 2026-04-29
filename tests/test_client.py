"""Tests for the py-d1 Cloudflare D1 REST API client."""

from __future__ import annotations

import json

import pytest
from pytest_httpx import HTTPXMock

from py_d1 import D1Client
from py_d1.errors import AuthenticationError, NotFoundError


class TestD1Client:
    def test_client_requires_token(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
        monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
        monkeypatch.delenv("D1_DATABASE_ID", raising=False)
        with pytest.raises(AuthenticationError, match="API token is required"):
            D1Client(token="", account_id="", database_id="")

    def test_client_constructs_with_credentials(self) -> None:
        client = D1Client(
            token="test-token",
            account_id="test-acct",
            database_id="test-db",
        )
        assert client.account_id == "test-acct"
        assert client.database_id == "test-db"

    def test_list_databases(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {
                        "uuid": "db-uuid-123",
                        "name": "my-db",
                        "created_at": "2024-01-01T00:00:00Z",
                        "version": "production",
                        "jurisdiction": None,
                    }
                ],
                "result_info": {
                    "count": 1,
                    "page": 1,
                    "per_page": 20,
                    "total_count": 1,
                },
            },
        )
        client = D1Client(token="test-token", account_id="test-acct")
        result = client.list_databases()
        assert result["success"] is True
        assert len(result["result"]) == 1
        assert result["result"][0]["name"] == "my-db"

    def test_get_database(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": {
                    "uuid": "test-db",
                    "name": "my-db",
                    "created_at": "2024-01-01T00:00:00Z",
                    "version": "production",
                    "file_size": 1024,
                    "num_tables": 3,
                },
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.get_database()
        assert result["success"] is True
        assert result["result"]["name"] == "my-db"

    def test_create_database(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": {
                    "uuid": "new-db-uuid",
                    "name": "new-db",
                    "created_at": "2024-01-01T00:00:00Z",
                    "version": "production",
                },
            },
        )
        client = D1Client(token="test-token", account_id="test-acct")
        result = client.create_database("new-db")
        assert result["success"] is True
        assert result["result"]["uuid"] == "new-db-uuid"

    def test_create_database_with_jurisdiction(self, httpx_mock: HTTPXMock) -> None:
        def match(request):
            body = json.loads(request.content)
            return body == {
                "name": "eu-db",
                "jurisdiction": "eu",
                "primary_location_hint": "weur",
            }

        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": {
                    "uuid": "eu-db-uuid",
                    "name": "eu-db",
                    "jurisdiction": "eu",
                },
            },
        )
        client = D1Client(token="test-token", account_id="test-acct")
        result = client.create_database(
            "eu-db", jurisdiction="eu", primary_location_hint="weur"
        )
        assert result["success"] is True

    def test_delete_database(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="DELETE",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db",
            json={"success": True, "errors": [], "messages": [], "result": {}},
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.delete_database()
        assert result["success"] is True

    def test_query(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/query",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {
                        "meta": {"duration": 0.5, "changes": 0},
                        "results": [{"id": 1, "name": "Alice"}],
                        "success": True,
                    }
                ],
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.query("SELECT * FROM users WHERE id = ?", ["1"])
        assert result["success"] is True
        assert result["result"][0]["results"][0]["name"] == "Alice"

    def test_query_with_params(self, httpx_mock: HTTPXMock) -> None:
        def match(request):
            body = json.loads(request.content)
            return body == {
                "sql": "SELECT * FROM t WHERE a = ? AND b = ?",
                "params": ["x", "y"],
            }

        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/query",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {"meta": {}, "results": [], "success": True}
                ],
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.query("SELECT * FROM t WHERE a = ? AND b = ?", ["x", "y"])
        assert result["success"] is True

    def test_batch_query(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/query",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {"meta": {}, "results": [{"id": 1}], "success": True},
                    {"meta": {}, "results": [], "success": True},
                ],
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.batch(
            [
                {"sql": "SELECT * FROM users WHERE id = ?", "params": ["1"]},
                {
                    "sql": "INSERT INTO users (id, name) VALUES (?, ?)",
                    "params": ["2", "Bob"],
                },
            ]
        )
        assert result["success"] is True
        assert len(result["result"]) == 2

    def test_raw_query(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/raw",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {
                        "meta": {"duration": 0.3},
                        "results": {
                            "columns": ["id", "name"],
                            "rows": [[1, "Alice"], [2, "Bob"]],
                        },
                        "success": True,
                    }
                ],
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.raw("SELECT * FROM users")
        assert result["success"] is True
        assert result["result"][0]["results"]["columns"] == ["id", "name"]

    def test_update_database(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="PUT",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": {
                    "uuid": "test-db",
                    "read_replication": {"mode": "auto"},
                },
            },
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.update_database(read_replication_mode="auto")
        assert result["success"] is True

    def test_patch_database(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="PATCH",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db",
            json={"success": True, "errors": [], "messages": [], "result": {}},
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.patch_database()
        assert result["success"] is True

    def test_restore(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/time_travel/restore",
            json={"success": True, "errors": [], "messages": [], "result": {}},
        )
        client = D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        )
        result = client.restore(bookmark="some-bookmark")
        assert result["success"] is True

    def test_not_found_error(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/nonexistent",
            status_code=404,
            json={
                "success": False,
                "errors": [{"code": 1000, "message": "Database not found"}],
                "messages": [],
                "result": None,
            },
        )
        client = D1Client(token="test-token", account_id="test-acct")
        with pytest.raises(NotFoundError):
            client.get_database(database_id="nonexistent")

    def test_context_manager(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={"success": True, "errors": [], "messages": [], "result": []},
        )
        with D1Client(token="test-token", account_id="test-acct") as client:
            result = client.list_databases()
            assert result["success"] is True


@pytest.mark.asyncio
class TestD1ClientAsync:
    async def test_alist_databases(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [],
            },
        )
        async with D1Client(token="test-token", account_id="test-acct") as client:
            result = await client.alist_databases()
            assert result["success"] is True

    async def test_aquery(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database/test-db/query",
            json={
                "success": True,
                "errors": [],
                "messages": [],
                "result": [
                    {
                        "meta": {},
                        "results": [{"id": 1}],
                        "success": True,
                    }
                ],
            },
        )
        async with D1Client(
            token="test-token", account_id="test-acct", database_id="test-db"
        ) as client:
            result = await client.aquery("SELECT 1")
            assert result["success"] is True

    async def test_async_context_manager(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            url="https://api.cloudflare.com/client/v4/accounts/test-acct/d1/database",
            json={"success": True, "errors": [], "messages": [], "result": []},
        )
        async with D1Client(token="test-token", account_id="test-acct") as client:
            result = await client.alist_databases()
            assert result["success"] is True
