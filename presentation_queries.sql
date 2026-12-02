-- Real RentCast staging data: these queries do not call the API.
SELECT COUNT(*) AS staged_listings,
       COUNT(list_price) AS listings_with_price,
       ROUND(AVG(list_price), 2) AS average_list_price
FROM api_import.sale_listing_stage;

SELECT property_type, COUNT(*) AS listings,
       ROUND(AVG(list_price), 2) AS average_list_price
FROM api_import.sale_listing_stage
GROUP BY property_type
ORDER BY listings DESC, property_type;

-- The remaining queries use fictional demonstration records in the ERD tables.
SELECT l.listing_id, p.city, p.property_type, l.list_price,
       a.first_name || ' ' || a.last_name AS agent
FROM listing AS l
JOIN property AS p ON p.property_id = l.property_id
JOIN agent AS a ON a.agent_id = l.agent_id
WHERE l.status = 'Active'
ORDER BY l.list_price;

SELECT a.agent_id, a.first_name, a.last_name,
       COUNT(s.sale_id) AS completed_sales,
       COALESCE(SUM(s.sale_price), 0) AS total_sales_value
FROM agent AS a
LEFT JOIN listing AS l ON l.agent_id = a.agent_id
LEFT JOIN offer AS o ON o.listing_id = l.listing_id
LEFT JOIN sale AS s ON s.offer_id = o.offer_id
GROUP BY a.agent_id, a.first_name, a.last_name
ORDER BY a.agent_id;

SELECT p.property_id, COUNT(o.client_id) AS owners,
       SUM(o.ownership_pct) AS total_ownership_pct
FROM property AS p
JOIN owns AS o ON o.property_id = p.property_id
GROUP BY p.property_id
ORDER BY p.property_id;
