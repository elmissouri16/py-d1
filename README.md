# py-d1

Python client for the [Cloudflare D1 REST API](https://developers.cloudflare.com/api/resources/d1/) — covers **all 11 endpoints** with sync + async interfaces.

## Installation

### From GitHub (recommended)

```bash
# uv — add as a dependency to your project
uv add git+https://github.com/elmissouri16/py-d1

# pip
pip install git+https://github.com/elmissouri16/py-d1
```

Or pin a specific version/tag:

```bash
uv add git+https://github.com/elmissouri16/py-d1@v0.1.0
```

In your `pyproject.toml`:

```toml
dependencies = [
    "py-d1 @ git+https://github.com/elmissouri16/py-d1",
]
```

### Local development

```bash
git clone https://github.com/elmissouri16/py-d1
cd py-d1
uv sync --all-extras     # install with dev deps
uv run pytest -v         # run tests
```

## Quick Start

```python
from py_d1 import D1Client

client = D1Client()

# Query with parameterized SQL
result = client.query(
    "SELECT * FROM users WHERE email = ?",
    ["alice@example.com"],
)

rows = result["result"][0]["results"]
for row in rows:
    print(row["id"], row["name"])
```

### With environment variables

Create a `.env` file (gitignored):

```env
CLOUDFLARE_API_TOKEN=your-token
CLOUDFLARE_ACCOUNT_ID=your-account-id
D1_DATABASE_ID=your-database-id
```

The client loads these automatically via `python-dotenv`. You can also pass them explicitly:

```python
client = D1Client(
    token="your-token",
    account_id="your-account-id",
    database_id="your-database-id",
)
```

### API Token Permissions

Create your token at [Cloudflare Dashboard → API Tokens](https://dash.cloudflare.com/profile/api-tokens).

For full access: **Account** → **D1** → **Edit**

---

## All API Operations

Every method accepts optional `account_id` and `database_id` overrides. If omitted, the defaults from `.env` or constructor are used.

### Database CRUD

```python
# List all databases in your account
client.list_databases()
client.list_databases(name="my-db")       # filter by name
client.list_databases(page=1, per_page=10) # pagination

# Get a specific database
client.get_database()
client.get_database(database_id="other-uuid")

# Create a database
client.create_database("my-new-db")
client.create_database(
    "eu-db",
    jurisdiction="eu",              # GDPR compliance
    primary_location_hint="weur",   # preferred region
)

# Update read replication
client.update_database(read_replication_mode="auto")

# Partial update (same params as put, optional)
client.patch_database(read_replication_mode="disabled")

# Delete (irreversible!)
client.delete_database()
client.delete_database(database_id="other-uuid")
```

**Available location hints:** `wnam`, `enam`, `weur`, `eeur`, `apac`, `oc`  
**Jurisdictions:** `eu`, `fedramp` (set at creation only, cannot be changed later)

### Single Queries

```python
# Parameterized query (prevents SQL injection)
result = client.query(
    "SELECT * FROM users WHERE id = ?",
    ["1"],
)

# Access results
rows = result["result"][0]["results"]
meta = result["result"][0]["meta"]

# Metadata available
print(meta["duration"])           # query execution time in ms
print(meta["changes"])            # rows modified (INSERT/UPDATE/DELETE)
print(meta["last_row_id"])        # last inserted row id
print(meta["rows_read"])          # rows scanned (including indices)
print(meta["rows_written"])
print(meta["size_after"])         # db size after query in bytes
print(meta["served_by_colo"])     # data center that handled the query
print(meta["served_by_region"])   # region
print(meta["served_by_primary"])  # True if handled by primary instance
```

### Raw Queries

The `/raw` endpoint returns results as columnar arrays instead of key-value objects. Lower bandwidth, faster for large result sets.

```python
result = client.raw("SELECT id, name, email FROM users")

data = result["result"][0]["results"]
# data = {
#   "columns": ["id", "name", "email"],
#   "rows": [[1, "Alice", "a@x.com"], [2, "Bob", "b@x.com"]]
#   }
# }

for row in data["rows"]:
    id_, name, email = row
```

### Batch Queries

Execute multiple SQL statements in a single HTTP request. You can mix SELECT, INSERT, UPDATE, DELETE freely.

```python
result = client.batch([
    {"sql": "SELECT COUNT(*) as c FROM users"},
    {"sql": "INSERT INTO logs (msg) VALUES (?)", "params": ["checkpoint"]},
    {"sql": "SELECT * FROM users WHERE id = ?", "params": ["1"]},
])

# result["result"] is a list of individual query results
count = result["result"][0]["results"][0]["c"]
insert_meta = result["result"][1]["meta"]
user_row = result["result"][2]["results"][0]
```

Batch raw (columnar output for all queries in batch):

```python
result = client.batch_raw([
    {"sql": "SELECT id, name FROM users"},
    {"sql": "SELECT id, title FROM posts"},
])

users = result["result"][0]["results"]  # {columns: [...], rows: [...]}
posts = result["result"][1]["results"]
```

### Multi-Statement SQL

Send multiple SQL statements separated by semicolons in a single `sql` string:

```python
result = client.query("SELECT 1 AS a; SELECT 2 AS b;")

# result["result"][0]["results"] → [{"a": 1}]
# result["result"][1]["results"] → [{"b": 2}]
```

### Import (File or SQL String)

The import workflow handles the full 4-step process automatically:
1. **init** — request upload URL from D1
2. **upload** — PUT the file to R2 presigned URL
3. **ingest** — tell D1 to consume the uploaded file
4. **poll** — wait until import completes (or errors)

```python
# Import from a .sql file
client.import_file("dump.sql")
client.import_file("dump.sql", poll_timeout=300)  # 5 min timeout

# Import from a SQL string
client.import_sql("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT UNIQUE
    );
    INSERT INTO users (name, email) VALUES ('Alice', 'a@x.com');
    INSERT INTO users (name, email) VALUES ('Bob', 'b@x.com');
""")

# Import raw bytes
client.import_sql(b"...", filename="data.sql")
```

The import operation **blocks your D1 database** for its duration. Returns the full response when complete, including final bookmark and query count:

```python
result = client.import_file("dump.sql")
info = result["result"]
print(info["status"])            # "complete"
print(info["result"]["num_queries"])  # queries executed
print(info["result"]["final_bookmark"])  # time-travel restore point
```

### Export

Exports the database as SQL (returns a signed R2 download URL). The export runs asynchronously and the client polls until complete.

```python
# Export entire database
result = client.export_database()

download_url = result["result"]["result"]["signed_url"]
filename = result["result"]["result"]["filename"]
# URL is valid for 1 hour

# Export with options
result = client.export_database(
    no_data=True,                # schema only, no data
    no_schema=True,              # data only, no CREATE TABLE statements
    tables=["users", "posts"],   # specific tables only
    poll_timeout=300,            # 5 min timeout (max 15 min default)
)
```

**Warning:** The database is unavailable for queries during export. For large databases, keep polling or the export auto-cancels.

### Time Travel Restore

Restore a database to a previous point in time using either a bookmark or ISO 8601 timestamp.

```python
# Restore to a bookmark (returned from import, export, or query responses)
client.restore(bookmark="00000013-ffffffff-00004ca7-90b029f26ab5bd88843c55c87b26f497")

# Restore to a timestamp
client.restore(timestamp="2024-01-01T00:00:00Z")
```

Bookmarks are returned in `meta` after queries and in import/export result payloads.

---

## Async Usage

Every sync method has an `a`-prefixed async counterpart:

```python
import asyncio
from py_d1 import D1Client

async def main():
    async with D1Client() as client:
        # Query
        result = await client.aquery("SELECT * FROM users")
        rows = result["result"][0]["results"]

        # Batch
        result = await client.abatch([
            {"sql": "SELECT COUNT(*) as c FROM users"},
            {"sql": "SELECT * FROM posts LIMIT 10"},
        ])

        # Import
        await client.aimport_file("dump.sql")

        # Export
        result = await client.aexport_database()
        url = result["result"]["result"]["signed_url"]

asyncio.run(main())
```

| Sync | Async |
|------|-------|
| `query` | `aquery` |
| `raw` | `araw` |
| `batch` | `abatch` |
| `batch_raw` | `abatch_raw` |
| `list_databases` | `alist_databases` |
| `get_database` | `aget_database` |
| `create_database` | `acreate_database` |
| `update_database` | `aupdate_database` |
| `patch_database` | `apatch_database` |
| `delete_database` | `adelete_database` |
| `import_file` | `aimport_file` |
| `import_sql` | `aimport_sql` |
| `export_database` | `aexport_database` |
| `restore` | `arestore` |

---

## Context Manager

The client implements `__enter__`/`__exit__` and `__aenter__`/`__aexit__`:

```python
# Sync context manager
with D1Client() as client:
    rows = client.query("SELECT * FROM users")
    for row in rows["result"][0]["results"]:
        print(row)

# Async context manager
async with D1Client() as client:
    rows = await client.aquery("SELECT * FROM users")
```

The context manager closes the underlying HTTP connection pool on exit.

---

## Response Structure

All Cloudflare API responses follow the same envelope:

```json
{
    "success": true,
    "errors": [],
    "messages": [],
    "result": { ... },
    "result_info": { ... }
}
```

- `success` — `true` if the API call completed
- `errors` — array of `{code, message}` objects if `success` is `false`
- `messages` — informational messages
- `result` — the actual API response payload
- `result_info` — pagination metadata (`count`, `page`, `per_page`, `total_count`)

### Query Result Items

Each query result item (`result["result"][0]`) contains:

| Field | Type | Description |
|-------|------|-------------|
| `results` | `list[dict]` | Array of row objects (key-value per column) |
| `meta.duration` | `float` | Query duration in ms |
| `meta.changes` | `int` | Rows modified (SQLite `total_changes()`) |
| `meta.last_row_id` | `int` | Last inserted row ID |
| `meta.rows_read` | `int` | Rows read (including indices) |
| `meta.rows_written` | `int` | Rows written |
| `meta.size_after` | `int` | Database size in bytes after query |
| `meta.served_by_colo` | `str` | Data center airport code (e.g. `LHR`, `CDG`) |
| `meta.served_by_region` | `str` | Region (`WNAM`, `ENAM`, `WEUR`, `EEUR`, `APAC`, `OC`) |
| `meta.served_by_primary` | `bool` | `True` if handled by primary instance |

### Raw Query Results

Raw results replace `results` (dicts) with columnar arrays:

```json
{
    "results": {
        "columns": ["id", "name"],
        "rows": [[1, "Alice"], [2, "Bob"]]
    },
    "meta": { ... }
}
```

### Database Info Fields

| Field | Type | Description |
|-------|------|-------------|
| `uuid` | `str` | Database identifier |
| `name` | `str` | Database name |
| `created_at` | `str` | ISO 8601 creation timestamp |
| `version` | `str` | `production` |
| `jurisdiction` | `str` or `null` | `eu`, `fedramp`, or `null` |
| `file_size` | `int` | Size in bytes |
| `num_tables` | `int` | Number of tables |
| `read_replication.mode` | `str` | `auto` or `disabled` |

---

## Error Handling

```python
from py_d1 import (
    D1Client,
    D1Error,
    AuthenticationError,
    NotFoundError,
    APIError,
)

try:
    result = client.query("SELECT * FROM nonexistent")
except AuthenticationError as e:
    print(f"Check your token: {e}")
except NotFoundError as e:
    print(f"Database or resource not found: {e}")
except APIError as e:
    print(f"API error [{e.code}]: {e}")
    for err in e.api_errors:
        print(f"  [{err['code']}] {err['message']}")
except D1Error as e:
    print(f"General D1 error: {e}")
```

Error types:

| Exception | HTTP | Cause |
|-----------|------|-------|
| `AuthenticationError` | 401/403 | Invalid or expired token |
| `NotFoundError` | 404 | Database/resource doesn't exist |
| `ConflictError` | 409 | Resource conflict |
| `APIError` | 4xx/5xx | Generic Cloudflare API error |
| `QueryError` | — | Query execution failure (has `.meta`) |
| `ImportFailedError` | — | Import operation failed |
| `ExportError` | — | Export operation failed |
| `D1Error` | — | Base exception (all above inherit from this) |

---

## Pydantic Models

The `py_d1.models` module provides typed models for all requests and responses:

```python
from py_d1.models import (
    DatabaseInfo,
    QueryResultItem,
    QueryMeta,
    CreateDatabaseRequest,
    ExportResponse,
    ImportResponse,
    ListDatabasesResponse,
    GetDatabaseResponse,
)

# Parse raw API dicts into typed models
info = DatabaseInfo(**response["result"])
```

All models are generated from the official Cloudflare D1 API schema.

---

## Full Endpoint Map

| # | Method | Path | Method |
|---|--------|------|--------|
| 1 | `GET` | `/d1/database` | `list_databases()` |
| 2 | `GET` | `/d1/database/{id}` | `get_database()` |
| 3 | `POST` | `/d1/database` | `create_database()` |
| 4 | `PUT` | `/d1/database/{id}` | `update_database()` |
| 5 | `PATCH` | `/d1/database/{id}` | `patch_database()` |
| 6 | `DELETE` | `/d1/database/{id}` | `delete_database()` |
| 7 | `POST` | `/d1/database/{id}/query` | `query()` / `batch()` |
| 8 | `POST` | `/d1/database/{id}/raw` | `raw()` / `batch_raw()` |
| 9 | `POST` | `/d1/database/{id}/export` | `export_database()` |
| 10 | `POST` | `/d1/database/{id}/import` | `import_file()` / `import_sql()` |
| 11 | `POST` | `/.../time_travel/restore` | `restore()` |

---

## Development

```bash
uv sync --all-extras
uv run pytest -v          # unit tests (19)
uv run ruff check .       # lint
uv run python integration_test.py  # live test against real D1
```

## License

MIT
