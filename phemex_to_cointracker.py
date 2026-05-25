import csv
import sys
import os
from datetime import datetime




def format_date(raw: str) -> str:
    """Convert 'YYYY-MM-DD HH:MM:SS' → 'MM/DD/YYYY HH:MM:SS' (CoinTracker format)."""
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            dt = datetime.strptime(raw.strip(), fmt)
            return dt.strftime("%m/%d/%Y %H:%M:%S")
        except ValueError:
            continue
    return raw.strip()  # return as-is if format is unexpected


def clean_amount(val: str) -> str:
    """Strip whitespace and return empty string for zero/blank fees."""
    val = val.strip()
    try:
        return "" if float(val) == 0 else val
    except ValueError:
        return val

def map_row(row: dict) -> dict:
    """
    Map a single Phemex row to a CoinTracker row.

    Phemex Types handled:
        Deposit   → Received only
        Withdraw  → Sent only
        Buy       → Received (crypto bought)
        Sell      → Sent (crypto sold)
    """
    tx_type   = row.get("Type", "").strip().lower()
    currency  = row.get("Currency", "").strip().upper()
    amount    = row.get("Amount", "").strip()
    fee       = clean_amount(row.get("Fee", "0"))
    fee_curr  = row.get("Fee Currency", "").strip().upper()
    date      = format_date(row.get("Date(UTC)", ""))

    received_qty  = ""
    received_curr = ""
    sent_qty      = ""
    sent_curr     = ""
    tag           = ""

    if tx_type == "deposit":
        received_qty  = amount
        received_curr = currency
        tag           = "transfer"

    elif tx_type == "withdraw":
        sent_qty  = amount
        sent_curr = currency
        tag       = "transfer"

    elif tx_type == "buy":
        received_qty  = amount
        received_curr = currency
        # No sent side recorded in basic Phemex export (no quote currency column)

    elif tx_type == "sell":
        sent_qty  = amount
        sent_curr = currency
        # No received side recorded in basic Phemex export

    else:
        # Unknown type: put in received side and flag
        received_qty  = amount
        received_curr = currency
        tag           = f"unknown:{tx_type}"

    return {
        "Date":                date,
        "Received Quantity":   received_qty,
        "Received Currency":   received_curr,
        "Sent Quantity":       sent_qty,
        "Sent Currency":       sent_curr,
        "Fee Amount":          fee,
        "Fee Currency":        fee_curr if fee else "",
        "Tag":                 tag,
    }

def convert(input_path: str, output_path: str):
    cointracker_fields = [
        "Date", "Received Quantity", "Received Currency",
        "Sent Quantity", "Sent Currency",
        "Fee Amount", "Fee Currency", "Tag",
    ]

    rows_in  = 0
    rows_out = 0
    skipped  = 0

    with open(input_path, newline="", encoding="utf-8-sig") as infile, \
         open(output_path, "w", newline="", encoding="utf-8") as outfile:

        reader = csv.DictReader(infile)
        writer = csv.DictWriter(outfile, fieldnames=cointracker_fields)
        writer.writeheader()

        for row in reader:
            rows_in += 1

            # Skip non-completed transactions
            status = row.get("Status", "Completed").strip().lower()
            if status not in ("completed", "success", ""):
                skipped += 1
                continue

            mapped = map_row(row)
            writer.writerow(mapped)
            rows_out += 1

    print(f"\n✅ Conversion complete!")
    print(f"   Input rows  : {rows_in}")
    print(f"   Output rows : {rows_out}")
    print(f"   Skipped     : {skipped}  (non-completed transactions)")
    print(f"   Output file : {output_path}\n")


def main():
    if len(sys.argv) < 2:
        print("Usage: python phemex_to_cointracker.py <input.csv> [output.csv]")
        sys.exit(1)

    input_path = sys.argv[1]

    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
    else:
        base = os.path.splitext(os.path.basename(input_path))[0]
        output_path = f"cointracker_{base}.csv"

    if not os.path.exists(input_path):
        print(f"❌ File not found: {input_path}")
        sys.exit(1)

    convert(input_path, output_path)


if __name__ == "__main__":
    main()
