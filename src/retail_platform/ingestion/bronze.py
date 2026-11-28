import argparse
import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg2
import pyarrow as pa
import pyarrow.parquet as pq
from psycopg2.extras import RealDictCursor

from retail_platform.config.settings import Settings, load_settings
from retail_platform.utils.storage import BronzeStorage

SOURCE_TABLES = ("customers", "products", "stores", "sales")
SOURCE_PK = {
    "customers": "customer_id",
    "products": "product_id",
    "stores": "store_id",
    "sales": "sale_id",
}

DDL = """
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS bronze.customers (
    customer_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    city TEXT NOT NULL,
    region TEXT NOT NULL,
    customer_since DATE NOT NULL,
    _run_id TEXT NOT NULL,
    _object_key TEXT NOT NULL,
    _ingested_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (customer_id, _run_id)
);

CREATE TABLE IF NOT EXISTS bronze.products (
    product_id INTEGER NOT NULL,
    sku TEXT NOT NULL,
    label TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price_mad NUMERIC(10, 2) NOT NULL,
    _run_id TEXT NOT NULL,
    _object_key TEXT NOT NULL,
    _ingested_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (product_id, _run_id)
);

CREATE TABLE IF NOT EXISTS bronze.stores (
    store_id INTEGER NOT NULL,
    store_code TEXT NOT NULL,
    city TEXT NOT NULL,
    region TEXT NOT NULL,
    opened_on DATE NOT NULL,
    _run_id TEXT NOT NULL,
    _object_key TEXT NOT NULL,
    _ingested_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (store_id, _run_id)
);

CREATE TABLE IF NOT EXISTS bronze.sales (
    sale_id BIGINT NOT NULL,
    sale_ts TIMESTAMP NOT NULL,
    customer_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    discount_pct NUMERIC(5, 2) NOT NULL,
    amount_mad NUMERIC(12, 2) NOT NULL,
    _run_id TEXT NOT NULL,
    _object_key TEXT NOT NULL,
    _ingested_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (sale_id, _run_id)
);

CREATE TABLE IF NOT EXISTS audit.ingestions (
    run_id TEXT NOT NULL,
    source_system TEXT NOT NULL,
    table_name TEXT NOT NULL,
    object_key TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    checksum TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (run_id, table_name)
);
"""


def fingerprint(rows: list[dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    encoded = sorted(
        json.dumps(row, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
        for row in rows
    )
    for payload in encoded:
        digest.update(payload)
    return digest.hexdigest()


def object_key(table: str, run_id: str) -> str:
    return f"erp/{table}/run_id={run_id}/part-0000.parquet"


def parquet_bytes(rows: list[dict[str, Any]]) -> bytes:
    sink = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), sink)
    return sink.getvalue()


def read_parquet(payload: bytes) -> list[dict[str, Any]]:
    return pq.read_table(io.BytesIO(payload)).to_pylist()


def prepare(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(DDL)
    connection.commit()


def fetch_source(settings: Settings, table: str) -> list[dict[str, Any]]:
    with psycopg2.connect(**settings.dsn) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(f"SELECT * FROM erp.{table} ORDER BY {SOURCE_PK[table]}")
            return [dict(row) for row in cursor.fetchall()]


def already_ingested(connection, run_id: str, table: str) -> bool:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM audit.ingestions WHERE run_id = %s AND table_name = %s",
            (run_id, table),
        )
        return cursor.fetchone() is not None


def insert_rows(
    connection,
    table: str,
    rows: list[dict[str, Any]],
    run_id: str,
    key: str,
    ingested_at: datetime,
) -> None:
    if not rows:
        return
    columns = list(rows[0])
    names = columns + ["_run_id", "_object_key", "_ingested_at"]
    column_sql = ", ".join(names)
    placeholders = ", ".join(["%s"] * len(names))
    sql = f"INSERT INTO bronze.{table} ({column_sql}) VALUES ({placeholders})"
    values = [
        tuple(row[column] for column in columns) + (run_id, key, ingested_at) for row in rows
    ]
    with connection.cursor() as cursor:
        cursor.executemany(sql, values)


def record_audit(
    connection,
    run_id: str,
    table: str,
    key: str,
    row_count: int,
    checksum: str,
    ingested_at: datetime,
) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO audit.ingestions "
            "(run_id, source_system, table_name, object_key, row_count, "
            "checksum, ingested_at, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (run_id, "erp", table, key, row_count, checksum, ingested_at, "success"),
        )


def ingest_all(settings: Settings) -> list[dict[str, Any]]:
    storage = BronzeStorage(settings)
    sources = {table: fetch_source(settings, table) for table in SOURCE_TABLES}
    digest = hashlib.sha256()
    for table in SOURCE_TABLES:
        digest.update(fingerprint(sources[table]).encode("utf-8"))
    run_id = digest.hexdigest()[:16]
    ingested_at = datetime.now(UTC)

    results: list[dict[str, Any]] = []
    with psycopg2.connect(**settings.dwh_dsn) as connection:
        prepare(connection)
        for table in SOURCE_TABLES:
            key = object_key(table, run_id)
            if already_ingested(connection, run_id, table):
                results.append({"table": table, "status": "skipped", "rows": 0, "key": key})
                continue
            payload = parquet_bytes(sources[table])
            checksum = hashlib.sha256(payload).hexdigest()
            if not storage.exists(key):
                storage.put(key, payload)
            rows = read_parquet(payload)
            insert_rows(connection, table, rows, run_id, key, ingested_at)
            record_audit(connection, run_id, table, key, len(rows), checksum, ingested_at)
            connection.commit()
            results.append({"table": table, "status": "loaded", "rows": len(rows), "key": key})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingère la source ERP dans la couche Bronze")
    parser.add_argument("--env-file", type=Path, default=None)
    args = parser.parse_args()
    for result in ingest_all(load_settings(args.env_file)):
        print(
            f"{result['table']}: {result['status']} rows={result['rows']} "
            f"key={result['key']}"
        )


if __name__ == "__main__":
    main()
