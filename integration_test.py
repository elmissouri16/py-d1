#!/usr/bin/env python3
"""
Live integration test for the D1 client against a real Cloudflare D1 database.
Uses .env credentials. Creates a temporary test table, runs all operations,
then cleans up.
"""

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from py_d1 import D1Client, D1Error


def indent(text: str, prefix: str = "  ") -> str:
    return prefix + text.replace("\n", "\n" + prefix)


def main():
    table = f"_py_d1_test_{uuid.uuid4().hex[:8]}"
    passed = 0
    failed = 0

    def ok(msg: str, detail: str = "") -> None:
        nonlocal passed
        passed += 1
        print(f"  ✓ {msg}")
        if detail:
            print(indent(str(detail), "    "))

    def fail(msg: str, err: str = "") -> None:
        nonlocal failed
        failed += 1
        print(f"  ✗ FAIL: {msg}")
        if err:
            print(indent(str(err), "      "))

    print("=" * 55)
    print("D1 Live Integration Test")
    print("=" * 55)

    client = D1Client()
    print(f"Account : {client.account_id}")
    print(f"Database: {client.database_id}\n")

    db = client.get_database()
    dbinfo = db["result"]
    print(f"DB Name : {dbinfo.get('name')}")
    print(f"Tables  : {dbinfo.get('num_tables')}")
    print(f"Size    : {dbinfo.get('file_size')} bytes\n")

    # --- 1. CREATE TABLE ---
    print("1. CREATE TABLE")
    sql = (
        f"CREATE TABLE IF NOT EXISTS {table} "
        "(id INTEGER PRIMARY KEY, name TEXT, value REAL)"
    )
    try:
        r = client.query(sql)
        ok("Table created", r["result"][0]["meta"])
    except D1Error as e:
        fail("CREATE TABLE", str(e))
        return 1

    # --- 2. INSERT single ---
    print("\n2. INSERT single row")
    try:
        r = client.query(
            f"INSERT INTO {table} (name, value) VALUES (?, ?)",
            ["Alice", "42.5"],
        )
        meta = r["result"][0]["meta"]
        detail = (
            f"changes={meta.get('changes')}, "
            f"last_row_id={meta.get('last_row_id')}"
        )
        ok(f"Inserted Alice ({detail})")
    except D1Error as e:
        fail("INSERT single", str(e))

    # --- 3. INSERT batch (multiple via batch API) ---
    print("\n3. BATCH INSERT 3 rows")
    try:
        stmts = [
            {"sql": f"INSERT INTO {table} (name, value) VALUES (?, ?)",
             "params": ["Bob", "99.9"]},
            {"sql": f"INSERT INTO {table} (name, value) VALUES (?, ?)",
             "params": ["Carol", "17.0"]},
            {"sql": f"INSERT INTO {table} (name, value) VALUES (?, ?)",
             "params": ["Dave", "88.1"]},
        ]
        r = client.batch(stmts)
        ok("Batch insert complete", [m["meta"] for m in r["result"]])
    except D1Error as e:
        fail("BATCH INSERT", str(e))

    # --- 4. SELECT all ---
    print("\n4. SELECT *")
    try:
        r = client.query(f"SELECT * FROM {table} ORDER BY id")
        rows = r["result"][0]["results"]
        detail = [
            f"{row['id']}: {row['name']} = {row['value']}"
            for row in rows
        ]
        ok(f"SELECT returned {len(rows)} rows", detail)
    except D1Error as e:
        fail("SELECT *", str(e))

    # --- 5. SELECT with params ---
    print("\n5. SELECT with params")
    try:
        sql = f"SELECT * FROM {table} WHERE value > ? ORDER BY value DESC"
        r = client.query(sql, ["50.0"])
        rows = r["result"][0]["results"]
        detail = [f"{row['name']}: {row['value']}" for row in rows]
        ok(f"Found {len(rows)} rows with value > 50", detail)
    except D1Error as e:
        fail("SELECT params", str(e))

    # --- 6. UPDATE ---
    print("\n6. UPDATE")
    try:
        r = client.query(f"UPDATE {table} SET value = 100.0 WHERE name = ?", ["Alice"])
        meta = r["result"][0]["meta"]
        ok(f"Updated Alice (changes={meta.get('changes')})")

        r2 = client.query(f"SELECT * FROM {table} WHERE name = ?", ["Alice"])
        ok(f"Verify: Alice.value = {r2['result'][0]['results'][0]['value']}")
    except D1Error as e:
        fail("UPDATE", str(e))

    # --- 7. DELETE ---
    print("\n7. DELETE")
    try:
        r = client.query(f"DELETE FROM {table} WHERE name = ?", ["Dave"])
        meta = r["result"][0]["meta"]
        ok(f"Deleted Dave (changes={meta.get('changes')})")

        r2 = client.query(f"SELECT COUNT(*) as c FROM {table}")
        count = r2["result"][0]["results"][0]["c"]
        ok(f"Remaining rows: {count}")
    except D1Error as e:
        fail("DELETE", str(e))

    # --- 8. RAW query ---
    print("\n8. RAW query (returns columnar arrays)")
    try:
        r = client.raw(f"SELECT id, name FROM {table} ORDER BY id")
        data = r["result"][0]["results"]
        ok(f"RAW columns: {data['columns']}", data["rows"])
    except D1Error as e:
        fail("RAW query", str(e))

    # --- 9. BATCH mixed (SELECT + INSERT) ---
    print("\n9. BATCH mixed")
    try:
        stmts = [
            {"sql": f"SELECT COUNT(*) as c FROM {table}"},
            {"sql": f"INSERT INTO {table} (name, value) VALUES (?, ?)",
             "params": ["Eve", "55.5"]},
            {"sql": f"SELECT * FROM {table} ORDER BY id DESC LIMIT 1"},
        ]
        r = client.batch(stmts)
        count = r["result"][0]["results"][0]["c"]
        last = r["result"][2]["results"][0]
        ok(f"Count before insert: {count}", f"Last inserted: {last}")
    except D1Error as e:
        fail("BATCH mixed", str(e))

    # --- 10. BATCH RAW mixed ---
    print("\n10. BATCH RAW mixed")
    try:
        r = client.batch_raw([
            {"sql": f"SELECT id, name FROM {table} ORDER BY id"},
            {"sql": f"SELECT COUNT(*) as c FROM {table}"},
        ])
        cols = r["result"][0]["results"]["columns"]
        ok(f"BATCH RAW cols: {cols}", r["result"][0]["results"]["rows"])
    except D1Error as e:
        fail("BATCH RAW", str(e))

    # --- 11. Complex multi-statement SQL ---
    print("\n11. Multi-statement SQL")
    try:
        r = client.query(
            f"SELECT 'hello' AS greeting; SELECT * FROM {table} LIMIT 1;"
        )
        greeting = r["result"][0]["results"][0]["greeting"]
        ok(f"Multi-stmt: {greeting}", r["result"][1]["results"])
    except D1Error as e:
        fail("Multi-statement", str(e))

    # --- 12. Get database info ---
    print("\n12. Database metadata")
    try:
        r = client.get_database()
        info = r["result"]
        keys = ["name", "num_tables", "version", "file_size"]
        ok("get_database", {k: info[k] for k in keys if k in info})
    except D1Error as e:
        fail("get_database", str(e))

    # --- 13. List databases in account ---
    print("\n13. List all databases")
    try:
        r = client.list_databases()
        dbs = r["result"]
        ok(f"Found {len(dbs)} databases", [d["name"] for d in dbs])
    except D1Error as e:
        fail("list_databases", str(e))

    # --- 14. List databases with name filter ---
    print("\n14. List databases (name filter)")
    try:
        r = client.list_databases(name=dbinfo.get("name", ""))
        dbs = r["result"]
        ok(f"Filtered: {len(dbs)} match", dbs[0]["name"] if dbs else "none")
    except D1Error as e:
        fail("list_databases filter", str(e))

    # --- 15. Export ---
    print("\n15. Export database (polling)...")
    try:
        r = client.export_database(
            tables=[table],
            no_data=False,
            no_schema=False,
            poll_timeout=120,
        )
        export_status = r["result"]["status"]
        signed_url = None
        if r["result"].get("result"):
            signed_url = r["result"]["result"]["signed_url"]
            detail = f"URL: {signed_url[:60]}..."
        else:
            detail = "no URL"
        ok(f"Export status: {export_status}", detail)
    except D1Error as e:
        fail("export", str(e))

    # --- 16. DROP TABLE (cleanup) ---
    print("\n16. Cleanup: DROP TABLE")
    try:
        client.query(f"DROP TABLE IF EXISTS {table}")
        ok("Table dropped")
    except D1Error as e:
        fail("DROP TABLE", str(e))

    # --- Summary ---
    print("\n" + "=" * 55)
    total = passed + failed
    print(f"Results: {passed}/{total} passed", end="")
    if failed:
        print(f", {failed} FAILED")
        return 1
    else:
        print(", all good!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
