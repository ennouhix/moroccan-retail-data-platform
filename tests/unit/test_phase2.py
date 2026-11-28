from datetime import date
from decimal import Decimal
from pathlib import Path

from retail_platform.config.settings import Settings
from retail_platform.generators.simulator import (
    build_customers,
    build_products,
    build_sales,
    build_stores,
    money,
    month_range,
)


def test_settings_masque_le_mot_de_passe() -> None:
    settings = Settings("user", "secret-a-ne-pas-afficher", "db", 5432, Path("data"))
    assert "secret-a-ne-pas-afficher" not in repr(settings)


def test_generation_deterministe() -> None:
    assert build_customers(25, 42) == build_customers(25, 42)
    assert build_products(10, 42) == build_products(10, 42)
    assert build_stores(42) == build_stores(42)


def test_ventes_coherentes() -> None:
    customers = build_customers(10, 42)
    products = build_products(5, 42)
    stores = build_stores(42)
    start = date(2024, 12, 1)
    _, end = month_range(start, 24)
    sales = list(build_sales(100, 42, customers, products, stores, start, 24))
    catalog = {product.product_id: product for product in products}

    assert len(sales) == 100
    assert [sale.sale_id for sale in sales] == list(range(1, 101))
    assert all(1 <= sale.customer_id <= 10 for sale in sales)
    assert all(sale.product_id in catalog for sale in sales)
    assert all(1 <= sale.store_id <= len(stores) for sale in sales)
    assert all(start <= sale.sale_ts.date() <= end for sale in sales)
    assert all(Decimal(0) <= sale.discount_pct <= Decimal("0.20") for sale in sales)
    assert all(
        sale.amount_mad
        == money(catalog[sale.product_id].unit_price_mad * sale.quantity * (1 - sale.discount_pct))
        for sale in sales
    )
