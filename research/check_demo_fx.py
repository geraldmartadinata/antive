"""Check the shipped FX reference via the public parse endpoint on a UTC date."""

import argparse
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai import currency_fx
from app import app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat, help="Demo date in UTC (YYYY-MM-DD)")
    args = parser.parse_args()

    with patch.object(currency_fx, "reference_day", return_value=args.day), TestClient(app) as client:
        response = client.post("/profiles/mahasiswa/parse", json={"text": "USD 50"})
    response.raise_for_status()
    draft = response.json()["draft"]
    quote = draft["fx_quote"]
    if draft["fx_status"] != "ok" or not quote:
        parser.exit(1, f"{args.day}: USD 50 needs confirmation ({draft['fx_reason'] or 'no quote'}). "
                       f"Check the ECB reference dated {currency_fx.AS_OF}.\n")
    if (quote["currency"] != "USD" or quote["amount"] != "50" or draft["price"] != quote["idr"]
            or quote["reference_only"] is not True or quote["stale"] is not False
            or draft["requires_confirmation"] is not True or draft["transaction_written"] is not False):
        parser.exit(1, f"{args.day}: USD 50 did not produce the expected unconfirmed IDR draft.\n")
    print(f"{args.day}: USD 50 -> {draft['price']} IDR (ECB {quote['as_of']}, confirmation required)")


if __name__ == "__main__":
    main()
