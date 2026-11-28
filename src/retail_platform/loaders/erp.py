import argparse
from pathlib import Path

import psycopg2

from retail_platform.config.settings import Settings, load_settings

DDL = """
CREATE SCHEMA IF NOT EXISTS erp;

CREATE TABLE IF NOT EXISTS erp.customers (
    customer_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    city TEXT NOT NULL,
    region TEXT NOT NULL,
    customer_since DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS erp.products (
    product_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price_mad NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS erp.stores (
    store_id INTEGER PRIMARY KEY,
    store_code TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL,
    region TEXT NOT NULL,
    opened_on DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS erp.sales (
    sale_id BIGINT PRIMARY KEY,
    sale_ts TIMESTAMP NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES erp.customers(customer_id),
    product_id INTEGER NOT NULL REFERENCES erp.products(product_id),
    store_id INTEGER NOT NULL REFERENCES erp.stores(store_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    discount_pct NUMERIC(5, 2) NOT NULL CHECK (discount_pct BETWEEN 0 AND 100),
    amount_mad NUMERIC(12, 2) NOT NULL
);
"""

COPY_STATEMENTS = {
    "customers": (
        "COPY erp.customers (customer_id, full_name, city, region, customer_since) "
        "FROM STDIN WITH CSV HEADER"
    ),
    "products": (
        "COPY erp.products (product_id, sku, label, category, unit_price_mad) "
        "FROM STDIN WITH CSV HEADER"
    ),
    "stores": (
        "COPY erp.stores (store_id, store_code, city, region, opened_on) "
        "FROM STDIN WITH CSV HEADER"
    ),
    "sales": (
        "COPY erp.sales "
        "(sale_id, sale_ts, customer_id, product_id, store_id, quantity, discount_pct, amount_mad) "
        "FROM STDIN WITH CSV HEADER"
    ),
}

TABLES = ("customers", "products", "stores", "sales")


def prepare_tables(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(DDL)
        cursor.execute("TRUNCATE TABLE erp.sales, erp.customers, erp.products, erp.stores")
    connection.commit()


def copy_table(connection, table: str, path: Path) -> int:
    with connection.cursor() as cursor:
        with path.open("r", encoding="utf-8", newline="") as handle:
            cursor.copy_expert(COPY_STATEMENTS[table], handle)
        cursor.execute(f"SELECT count(*) FROM erp.{table}")
        count = cursor.fetchone()[0]
    connection.commit()
    return int(count)


def load(data_dir: Path, settings: Settings) -> dict[str, int]:
    with psycopg2.connect(**settings.dsn) as connection:
        prepare_tables(connection)
        return {table: copy_table(connection, table, data_dir / f"{table}.csv") for table in TABLES}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Charge la source ERP simulée dans retail_source.erp"
    )
    parser.add_argument("--data", type=Path, default=None)
    parser.add_argument("--env-file", type=Path, default=None)
    args = parser.parse_args()

    settings = load_settings(args.env_file)
    data_dir = args.data or settings.data_dir
    counts = load(data_dir, settings)
    details = ", ".join(f"{name}={value}" for name, value in counts.items())
    print(f"Chargement ERP terminé : {details}")


if __name__ == "__main__":
    main()
