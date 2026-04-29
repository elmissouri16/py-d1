#!/usr/bin/env python3
"""Quick live smoke test against your D1 database using .env credentials."""

import sys
from pathlib import Path

# Allow running from repo root
sys.path.insert(0, str(Path(__file__).parent / "src"))

from py_d1 import AuthenticationError, D1Client, D1Error, NotFoundError


def main():
    print("=== D1 Live Smoke Test ===\n")

    try:
        client = D1Client()
    except AuthenticationError as e:
        print(f"FAIL: {e}")
        return 1

    print(f"Account ID : {client.account_id}")
    print(f"Database ID: {client.database_id}")

    # 1. Get database info
    print("\n--- Get Database ---")
    try:
        db = client.get_database()
        info = db["result"]
        print(f"  Name      : {info.get('name')}")
        print(f"  UUID      : {info.get('uuid')}")
        print(f"  Created   : {info.get('created_at')}")
        print(f"  Version   : {info.get('version')}")
        print(f"  Tables    : {info.get('num_tables')}")
        print(f"  File size : {info.get('file_size')} bytes")
        print("  OK")
    except NotFoundError:
        print("  Database not found — check D1_DATABASE_ID in .env")
        return 1
    except D1Error as e:
        print(f"  FAIL: {e}")
        return 1

    # 2. Run a simple query
    print("\n--- Query: SELECT 1 ---")
    try:
        result = client.query("SELECT 1 AS one")
        rows = result["result"][0]["results"]
        meta = result["result"][0]["meta"]
        print(f"  Result: {rows}")
        print(f"  Duration: {meta.get('duration')}ms")
        print(f"  Colo: {meta.get('served_by_colo')}")
        print("  OK")
    except D1Error as e:
        print(f"  FAIL: {e}")
        return 1

    # 3. List all tables
    print("\n--- Tables ---")
    try:
        result = client.query(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        rows = result["result"][0]["results"]
        for row in rows:
            print(f"  {row['name']}")
        if not rows:
            print("  (no tables found)")
    except D1Error as e:
        print(f"  FAIL: {e}")
        return 1

    # 4. List all databases in account
    print("\n--- All Databases ---")
    try:
        result = client.list_databases()
        dbs = result.get("result", [])
        for db_info in dbs:
            print(f"  {db_info['name']} ({db_info['uuid']})")
        print(f"  Total: {len(dbs)}")
    except D1Error as e:
        print(f"  FAIL: {e}")
        return 1

    print("\n✅ All checks passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
