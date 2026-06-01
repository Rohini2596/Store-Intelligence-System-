from pathlib import Path

from pipeline.pos import (
    parse_pos_datetime,
    load_invoice_transactions,
)


def test_parse_pos_datetime():
    dt = parse_pos_datetime("10-04-2026", "12:30:00")

    assert dt.year == 2026
    assert dt.month == 4
    assert dt.day == 10


def test_load_invoice_transactions(tmp_path):
    csv_file = tmp_path / "pos.csv"

    csv_file.write_text(
        """invoice_number,order_id,order_date,order_time,total_amount,store_id
INV1,ORD1,10-04-2026,10:00:00,100,ST1008
INV1,ORD1,10-04-2026,10:00:00,200,ST1008
INV2,ORD2,10-04-2026,11:00:00,50,ST1008
"""
    )

    transactions = load_invoice_transactions(csv_file)

    assert len(transactions) == 2

    inv1 = next(t for t in transactions if t.invoice_number == "INV1")

    assert inv1.basket_value_inr == 300.0