"""Import a deliberately small, manually approved batch of RentCast listings."""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import psycopg

MAX_ATTEMPTS = 10
MAX_RECORDS = 100
MAX_RESPONSE_BYTES = 5_000_000
LOCK_ID = 47102026
ENDPOINT = "https://api.rentcast.io/v1/listings/sale"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect refused", headers, fp)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Show shared request budget")
    parser.add_argument("--zip", help="Five-digit ZIP code for a sale listing search")
    parser.add_argument("--limit", type=int, default=50, help="Records per request (1-100)")
    args = parser.parse_args(argv)
    if args.status:
        if args.zip is not None or args.limit != 50:
            parser.error("--status cannot be combined with a search")
    elif not args.zip or not re.fullmatch(r"[0-9]{5}", args.zip):
        parser.error("supply a five-digit --zip, or use --status")
    if not 1 <= args.limit <= MAX_RECORDS:
        parser.error("--limit must be between 1 and 100")
    return args


def reserve_attempt(conn, zip_code, limit):
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        count = conn.execute("SELECT count(*) FROM api_import.request_attempt").fetchone()[0]
        if count >= MAX_ATTEMPTS:
            raise RuntimeError("Shared request budget exhausted; no request was sent.")
        conn.execute(
            "INSERT INTO api_import.request_attempt (zip_code, requested_limit) VALUES (%s, %s)",
            (zip_code, limit),
        )
    return count + 1


def fetch_listings(api_key, zip_code, limit):
    query = urllib.parse.urlencode({"zipCode": zip_code, "limit": limit, "status": "Active"})
    request = urllib.request.Request(
        ENDPOINT + "?" + query,
        headers={"Accept": "application/json", "X-Api-Key": api_key},
    )
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=30) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("API response exceeds the 5 MB safety limit.")
    records = json.loads(body)
    if not isinstance(records, list) or len(records) > limit:
        raise ValueError("Unexpected API response: expected a list within the requested limit.")
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
            raise ValueError("Unexpected API response: each listing must have a property ID.")
    return records


def stage_listings(conn, records):
    fields = (
        "id", "addressLine1", "addressLine2", "city", "state", "zipCode",
        "propertyType", "bedrooms", "bathrooms", "squareFootage", "yearBuilt",
        "price", "status", "listedDate",
    )
    query = """
        INSERT INTO api_import.sale_listing_stage
            (source_id, address_line_1, address_line_2, city, state, zip_code,
             property_type, bedrooms, bathrooms, square_feet, year_built,
             list_price, listing_status, listed_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_id) DO UPDATE SET
            address_line_1 = EXCLUDED.address_line_1,
            address_line_2 = EXCLUDED.address_line_2,
            city = EXCLUDED.city, state = EXCLUDED.state, zip_code = EXCLUDED.zip_code,
            property_type = EXCLUDED.property_type, bedrooms = EXCLUDED.bedrooms,
            bathrooms = EXCLUDED.bathrooms, square_feet = EXCLUDED.square_feet,
            year_built = EXCLUDED.year_built, list_price = EXCLUDED.list_price,
            listing_status = EXCLUDED.listing_status, listed_date = EXCLUDED.listed_date,
            imported_at = CURRENT_TIMESTAMP
    """
    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(query, [tuple(record.get(field) for field in fields) for record in records])


def main(argv=None):
    args = parse_args(argv)
    if not os.environ.get("DATABASE_URL"):
        raise RuntimeError("Set DATABASE_URL to your shared PostgreSQL connection string.")
    api_key = None
    if not args.status:
        api_key = os.environ.get("RENTCAST_API_KEY")
        if not api_key or not api_key.strip():
            raise RuntimeError("Set RENTCAST_API_KEY before requesting listings.")
        print(f"This will make ONE billable-eligible RentCast request for ZIP {args.zip}.")
        print("Check the RentCast dashboard first; this tool cannot see external usage.")
        if input("Type FETCH to continue: ").strip() != "FETCH":
            print("Cancelled; no request sent.")
            return

    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        if not conn.pgconn.ssl_in_use:
            raise RuntimeError("The database connection must use SSL; no request was sent.")
        if args.status:
            count = conn.execute("SELECT count(*) FROM api_import.request_attempt").fetchone()[0]
            print(f"Shared lifetime request attempts: {count}/{MAX_ATTEMPTS}.")
            return
        attempt = reserve_attempt(conn, args.zip, args.limit)
        print(f"Reserved attempt {attempt}/{MAX_ATTEMPTS}; failures also use a slot.")
        records = fetch_listings(api_key, args.zip, args.limit)
        stage_listings(conn, records)
        print(f"Staged {len(records)} listings; ERD tables were not changed.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, psycopg.Error) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        sys.exit(1)
