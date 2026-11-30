BEGIN;

-- Operational staging is separate from the ERD's business tables.
CREATE SCHEMA api_import;

CREATE TABLE api_import.request_attempt (
    attempt_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    zip_code CHAR(5) NOT NULL,
    requested_limit INT NOT NULL CHECK (requested_limit BETWEEN 1 AND 100)
);

CREATE TABLE api_import.sale_listing_stage (
    source_id TEXT PRIMARY KEY,
    address_line_1 TEXT,
    address_line_2 TEXT,
    city TEXT,
    state TEXT,
    zip_code TEXT,
    property_type TEXT,
    bedrooms NUMERIC,
    bathrooms NUMERIC,
    square_feet NUMERIC,
    year_built INT,
    list_price NUMERIC,
    listing_status TEXT,
    listed_date TIMESTAMPTZ,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMIT;
