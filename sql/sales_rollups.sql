-- Table sales has one row per date, region, channel and product in the simulation.
-- Money is additive in integer cents. Aggregate the rounded line discounts.
-- Example: SELECT * FROM sales_by_region ORDER BY net_cents DESC;

CREATE VIEW IF NOT EXISTS sales_by_region AS
SELECT region,
       COUNT(*) AS sales_lines,
       SUM(units) AS units,
       SUM(gross_cents) AS gross_cents,
       SUM(discount_cents) AS discount_cents,
       SUM(net_cents) AS net_cents,
       1.0 * SUM(discount_cents) / NULLIF(SUM(gross_cents), 0) AS effective_discount
FROM sales
GROUP BY region;

CREATE VIEW IF NOT EXISTS sales_by_product AS
SELECT product,
       COUNT(*) AS sales_lines,
       SUM(units) AS units,
       SUM(gross_cents) AS gross_cents,
       SUM(discount_cents) AS discount_cents,
       SUM(net_cents) AS net_cents,
       1.0 * SUM(discount_cents) / NULLIF(SUM(gross_cents), 0) AS effective_discount
FROM sales
GROUP BY product;

CREATE VIEW IF NOT EXISTS sales_by_channel AS
SELECT channel,
       COUNT(*) AS sales_lines,
       SUM(units) AS units,
       SUM(gross_cents) AS gross_cents,
       SUM(discount_cents) AS discount_cents,
       SUM(net_cents) AS net_cents,
       1.0 * SUM(discount_cents) / NULLIF(SUM(gross_cents), 0) AS effective_discount
FROM sales
GROUP BY channel;

CREATE VIEW IF NOT EXISTS sales_by_month AS
SELECT substr(date, 1, 7) AS month,
       COUNT(*) AS sales_lines,
       SUM(units) AS units,
       SUM(gross_cents) AS gross_cents,
       SUM(discount_cents) AS discount_cents,
       SUM(net_cents) AS net_cents,
       1.0 * SUM(discount_cents) / NULLIF(SUM(gross_cents), 0) AS effective_discount
FROM sales
GROUP BY substr(date, 1, 7);
