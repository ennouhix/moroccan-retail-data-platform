from datetime import date
from decimal import Decimal

from retail_platform.ingestion.bronze import fingerprint, object_key, parquet_bytes, read_parquet


def test_fingerprint_deterministe() -> None:
    rows = [{"id": 1, "label": "A"}, {"id": 2, "label": "B"}]
    assert fingerprint(rows) == fingerprint(list(reversed(rows)))
    assert fingerprint(rows) != fingerprint(rows + [{"id": 3, "label": "C"}])


def test_object_key_contient_run_id() -> None:
    assert object_key("sales", "abc123") == "erp/sales/run_id=abc123/part-0000.parquet"


def test_parquet_aller_retour() -> None:
    rows = [
        {"sale_id": 1, "amount_mad": Decimal("12.30"), "sale_date": date(2026, 1, 2)},
        {"sale_id": 2, "amount_mad": Decimal("8.00"), "sale_date": date(2026, 1, 3)},
    ]
    assert read_parquet(parquet_bytes(rows)) == rows
