import argparse
import csv
import random
from collections.abc import Iterable, Iterator
from dataclasses import astuple, dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

CITIES = (
    ("Casablanca", "Grand Casablanca"),
    ("Rabat", "Rabat-Salé-Kénitra"),
    ("Marrakech", "Marrakech-Safi"),
    ("Fès", "Fès-Meknès"),
    ("Tanger", "Tanger-Tétouan-Al Hoceïma"),
    ("Agadir", "Souss-Massa"),
    ("Meknès", "Fès-Meknès"),
    ("Oujda", "Oriental"),
    ("Tétouan", "Tanger-Tétouan-Al Hoceïma"),
    ("Safi", "Marrakech-Safi"),
)
CATEGORIES = ("Épicerie", "Boissons", "Hygiène", "Textile", "Électronique", "Bazar")
FIRST_NAMES = (
    "Amina", "Fatima", "Mohammed", "Ahmed", "Youssef",
    "Sara", "Karim", "Nadia", "Omar", "Hassan",
)
LAST_NAMES = (
    "Benali", "El Idrissi", "Bouzid", "El Amrani", "Bennani",
    "Chaabi", "Najemi", "Alami", "Dahmani", "Outmani",
)


@dataclass(frozen=True)
class Customer:
    customer_id: int
    full_name: str
    city: str
    region: str
    customer_since: date


@dataclass(frozen=True)
class Product:
    product_id: int
    sku: str
    label: str
    category: str
    unit_price_mad: Decimal


@dataclass(frozen=True)
class Store:
    store_id: int
    store_code: str
    city: str
    region: str
    opened_on: date


@dataclass(frozen=True)
class Sale:
    sale_id: int
    sale_ts: datetime
    customer_id: int
    product_id: int
    store_id: int
    quantity: int
    discount_pct: Decimal
    amount_mad: Decimal


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def month_range(start: date, months: int) -> tuple[date, date]:
    index = start.year * 12 + start.month - 1 + months
    end = date(index // 12, index % 12 + 1, 1) - timedelta(days=1)
    return start, end


def build_customers(count: int, seed: int) -> list[Customer]:
    rng = random.Random(seed)
    customers: list[Customer] = []
    for index in range(1, count + 1):
        city, region = rng.choice(CITIES)
        full_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        since = date(rng.randint(2015, 2025), rng.randint(1, 12), rng.randint(1, 28))
        customers.append(Customer(index, full_name, city, region, since))
    return customers


def build_products(count: int, seed: int) -> list[Product]:
    rng = random.Random(seed + 1)
    products: list[Product] = []
    for index in range(1, count + 1):
        category = rng.choice(CATEGORIES)
        price = Decimal(rng.randrange(500, 50000)) / Decimal(100)
        products.append(
            Product(index, f"SKU-{index:05d}", f"{category} {index:03d}", category, price)
        )
    return products


def build_stores(seed: int) -> list[Store]:
    rng = random.Random(seed + 2)
    stores: list[Store] = []
    for index, (city, region) in enumerate(CITIES, start=1):
        opened = date(rng.randint(2010, 2020), rng.randint(1, 12), rng.randint(1, 28))
        stores.append(Store(index, f"MAG-{index:03d}", city, region, opened))
    return stores


def build_sales(
    count: int,
    seed: int,
    customers: list[Customer],
    products: list[Product],
    stores: list[Store],
    start: date,
    months: int,
) -> Iterator[Sale]:
    rng = random.Random(seed + 3)
    first_day = datetime(start.year, start.month, start.day)
    _, last_day = month_range(start, months)
    span = (last_day - start).days + 1
    for index in range(1, count + 1):
        product = rng.choice(products)
        customer = rng.choice(customers)
        store = rng.choice(stores)
        quantity = rng.randint(1, 5)
        discount = Decimal(rng.randrange(0, 21)) / Decimal(100)
        amount = money(product.unit_price_mad * quantity * (Decimal(1) - discount))
        sale_ts = first_day + timedelta(seconds=rng.randrange(span * 86400))
        yield Sale(
            index,
            sale_ts,
            customer.customer_id,
            product.product_id,
            store.store_id,
            quantity,
            discount,
            amount,
        )


def write_csv(path: Path, header: tuple[str, ...], rows: Iterable[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère une source ERP simulée en CSV")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--customers", type=int, default=200)
    parser.add_argument("--products", type=int, default=50)
    parser.add_argument("--sales", type=int, default=5000)
    parser.add_argument("--start-date", default="2024-12-01")
    parser.add_argument("--months", type=int, default=24)
    parser.add_argument("--out", type=Path, default=Path("data/generated"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    customers = build_customers(args.customers, args.seed)
    products = build_products(args.products, args.seed)
    stores = build_stores(args.seed)
    start = date.fromisoformat(args.start_date)
    sales = build_sales(args.sales, args.seed, customers, products, stores, start, args.months)

    write_csv(
        args.out / "customers.csv",
        ("customer_id", "full_name", "city", "region", "customer_since"),
        map(astuple, customers),
    )
    write_csv(
        args.out / "products.csv",
        ("product_id", "sku", "label", "category", "unit_price_mad"),
        map(astuple, products),
    )
    write_csv(
        args.out / "stores.csv",
        ("store_id", "store_code", "city", "region", "opened_on"),
        map(astuple, stores),
    )
    write_csv(
        args.out / "sales.csv",
        (
            "sale_id", "sale_ts", "customer_id", "product_id", "store_id",
            "quantity", "discount_pct", "amount_mad",
        ),
        map(astuple, sales),
    )
    print(
        f"CSV générés dans {args.out} : customers={len(customers)}, "
        f"products={len(products)}, stores={len(stores)}, sales={args.sales}"
    )


if __name__ == "__main__":
    main()
