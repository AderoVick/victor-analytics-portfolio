-- sales_rollups.sql
-- Simple rollups on the sample dataset structure

-- Total revenue by region
SELECT region, SUM(units * unit_price * (1 - discount_pct)) AS revenue
FROM sales
GROUP BY region
ORDER BY revenue DESC;

-- Units by product
SELECT product, SUM(units) AS total_units
FROM sales
GROUP BY product
ORDER BY total_units DESC;
