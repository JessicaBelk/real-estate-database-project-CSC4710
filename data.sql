-- Fictional demonstration data only. No person, property, or transaction here
-- should be represented as a RentCast record or as a real-world relationship.
-- Run only after reviewing this script; it refuses to populate nonempty tables.
BEGIN;

LOCK TABLE office, agent, client, property, owns, property_feature,
    listing, showing, offer, sale IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM office) OR EXISTS (SELECT 1 FROM agent)
       OR EXISTS (SELECT 1 FROM client) OR EXISTS (SELECT 1 FROM property)
       OR EXISTS (SELECT 1 FROM owns) OR EXISTS (SELECT 1 FROM property_feature)
       OR EXISTS (SELECT 1 FROM listing) OR EXISTS (SELECT 1 FROM showing)
       OR EXISTS (SELECT 1 FROM offer) OR EXISTS (SELECT 1 FROM sale) THEN
        RAISE EXCEPTION 'Demo data requires all ten ERD tables to be empty';
    END IF;
END;
$$;

INSERT INTO office (office_id, office_name, city, state) VALUES
    (1, 'Demo Midtown Office', 'Atlanta', 'GA'),
    (2, 'Demo Decatur Office', 'Decatur', 'GA');

INSERT INTO agent (agent_id, first_name, last_name, email, license_no, hire_date, office_id) VALUES
    (1, 'Avery', 'Example', 'avery@example.com', 'DEMO-001', '2020-03-15', 1),
    (2, 'Jordan', 'Example', 'jordan@example.com', 'DEMO-002', '2022-06-01', 1),
    (3, 'Morgan', 'Example', 'morgan@example.com', 'DEMO-003', '2021-09-10', 2);

INSERT INTO client (client_id, first_name, last_name, email, date_registered) VALUES
    (1, 'Taylor', 'Demo', 'taylor@example.com', '2024-01-10'),
    (2, 'Riley', 'Demo', 'riley@example.com', '2024-02-20'),
    (3, 'Casey', 'Demo', 'casey@example.com', '2024-04-05'),
    (4, 'Jamie', 'Demo', 'jamie@example.com', '2024-05-12'),
    (5, 'Quinn', 'Demo', 'quinn@example.com', '2025-01-15'),
    (6, 'Parker', 'Demo', 'parker@example.com', '2025-02-18');

-- These are made-up addresses, not imported RentCast properties.
INSERT INTO property (property_id, street, city, state, zip_code, property_type,
                      bedrooms, bathrooms, square_feet, year_built) VALUES
    (1, '1 Demo Way', 'Atlanta', 'GA', '30309', 'Condo', 2, 2, 1200, 2015),
    (2, '2 Demo Way', 'Atlanta', 'GA', '30309', 'Condo', 1, 1, 800, 2018),
    (3, '3 Demo Way', 'Decatur', 'GA', '30030', 'House', 3, 2, 1800, 2005),
    (4, '4 Demo Way', 'Decatur', 'GA', '30030', 'House', 4, 3, 2400, 2010);

INSERT INTO owns (client_id, property_id, ownership_pct, acquired_date) VALUES
    (5, 1, 100, '2025-02-28'),
    (6, 2, 100, '2025-04-30'),
    (3, 3, 50, '2019-04-01'),
    (4, 3, 50, '2019-04-01'),
    (4, 4, 100, '2018-08-01');

INSERT INTO property_feature (property_id, feature) VALUES
    (1, 'Balcony'), (1, 'Parking'),
    (2, 'Gym access'),
    (3, 'Garden'), (3, 'Garage'),
    (4, 'Garage'), (4, 'Patio');

INSERT INTO listing (listing_id, property_id, agent_id, listing_type, list_price,
                     list_date, expiry_date, status) VALUES
    (1, 1, 1, 'Sale', 400000, '2025-01-01', '2025-06-30', 'Sold'),
    (2, 2, 2, 'Sale', 300000, '2025-03-01', '2025-08-31', 'Sold'),
    (3, 3, 3, 'Sale', 500000, '2026-10-01', '2027-03-31', 'Active'),
    (4, 4, 3, 'Sale', 650000, '2026-11-01', '2027-04-30', 'Active');

INSERT INTO showing (listing_id, showing_datetime, client_id, status, feedback) VALUES
    (1, '2025-01-15 10:00:00', 5, 'Completed', 'Liked the balcony'),
    (2, '2025-03-15 14:00:00', 6, 'Completed', 'Liked the location'),
    (3, '2026-11-05 11:00:00', 5, 'Completed', 'Interested in the garden'),
    (4, '2026-11-20 13:00:00', 6, 'Completed', 'Liked the space');

INSERT INTO offer (offer_id, listing_id, client_id, offer_amount, offer_date,
                   expiry_date, financing_type, status) VALUES
    (1, 1, 5, 390000, '2025-01-20', '2025-01-27', 'Mortgage', 'Accepted'),
    (2, 2, 6, 295000, '2025-03-20', '2025-03-27', 'Cash', 'Accepted'),
    (3, 3, 5, 475000, '2026-11-10', '2026-11-17', 'Mortgage', 'Rejected'),
    (4, 4, 6, 625000, '2026-11-25', '2026-12-05', 'Mortgage', 'Pending');

INSERT INTO sale (sale_id, offer_id, closing_date, sale_price, commission_rate) VALUES
    (1, 1, '2025-02-28', 390000, 0.03),
    (2, 2, '2025-04-30', 295000, 0.03);

COMMIT;