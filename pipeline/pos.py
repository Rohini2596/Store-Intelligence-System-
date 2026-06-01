import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

@dataclass(frozen=True)
class POSTransaction:
    invoice_number: str
    order_id: str
    timestamp: datetime
    basket_value_inr: float
    store_id: str

def parse_pos_datetime(order_date: str, order_time: str) -> datetime:
    naive = datetime.strptime(f"{order_date} {order_time}", "%d-%m-%Y %H:%M:%S")
    return naive.replace(tzinfo=timezone.utc)

def load_invoice_transactions(path: str | Path) -> list[POSTransaction]:
    invoices: dict[str, dict] = {}

    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            invoice_number = row["invoice_number"]

            if invoice_number not in invoices:
                invoices[invoice_number] = {
                    "invoice_number": invoice_number,
                    "order_id": row["order_id"],
                    "timestamp": parse_pos_datetime(row["order_date"], row["order_time"]),
                    "basket_value_inr": 0.0,
                    "store_id": row["store_id"],
                }

            invoices[invoice_number]["basket_value_inr"] += float(row["total_amount"])

    return [POSTransaction(**item) for item in invoices.values()]