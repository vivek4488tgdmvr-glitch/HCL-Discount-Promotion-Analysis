-- HCL Career Shaper Project 5: Oracle SQL
-- Run in Oracle SQL Developer. Create the tables, then import the CSV files.
-- Date columns should be loaded as DATE; numeric columns as NUMBER.

CREATE TABLE promotion_master (
    promotion_id VARCHAR2(10) PRIMARY KEY,
    promotion_name VARCHAR2(100),
    start_date DATE,
    end_date DATE,
    advertised_discount_pct NUMBER(5,2)
);

CREATE TABLE sales_data (
    sales_key NUMBER PRIMARY KEY,
    sales_date DATE,
    store VARCHAR2(30),
    product_id VARCHAR2(10),
    product_name VARCHAR2(100),
    category VARCHAR2(40),
    units_sold NUMBER,
    unit_price NUMBER(12,2),
    unit_cost NUMBER(12,2),
    promo_ids VARCHAR2(100),
    promo_names VARCHAR2(250),
    promotion_flag NUMBER(1),
    discount_pct NUMBER(5,2),
    gross_revenue NUMBER(14,2),
    discount_amount NUMBER(14,2),
    net_revenue NUMBER(14,2),
    total_cost NUMBER(14,2),
    profit NUMBER(14,2),
    injected_outlier NUMBER(1)
);

CREATE TABLE sales_promotion_bridge (
    sales_key NUMBER,
    promotion_id VARCHAR2(10),
    CONSTRAINT fk_sp_sales FOREIGN KEY (sales_key) REFERENCES sales_data(sales_key),
    CONSTRAINT fk_sp_promo FOREIGN KEY (promotion_id) REFERENCES promotion_master(promotion_id)
);

-- 1. Overall sales and discount summary
SELECT
    CASE WHEN promotion_flag = 1 THEN 'Promotion' ELSE 'No Promotion' END AS sales_type,
    SUM(units_sold) AS units_sold,
    SUM(gross_revenue) AS gross_revenue,
    SUM(discount_amount) AS discount_amount,
    SUM(net_revenue) AS net_revenue,
    SUM(profit) AS profit
FROM sales_data
GROUP BY promotion_flag
ORDER BY promotion_flag;

-- 2. Conditional aggregation: promotion vs non-promotion
SELECT
    category,
    SUM(CASE WHEN promotion_flag = 1 THEN net_revenue ELSE 0 END) AS promo_revenue,
    SUM(CASE WHEN promotion_flag = 0 THEN net_revenue ELSE 0 END) AS non_promo_revenue,
    SUM(CASE WHEN promotion_flag = 1 THEN units_sold ELSE 0 END) AS promo_units,
    SUM(CASE WHEN promotion_flag = 0 THEN units_sold ELSE 0 END) AS non_promo_units
FROM sales_data
GROUP BY category
ORDER BY category;

-- 3. Campaign-level performance.
-- Overlapping campaigns are attributed to each campaign through the bridge table.
-- Therefore campaign totals are NOT additive: a sale exposed to two campaigns appears twice.
SELECT
    p.promotion_id,
    p.promotion_name,
    COUNT(DISTINCT b.sales_key) AS exposed_sales_rows,
    SUM(s.net_revenue) AS attributed_net_revenue,
    SUM(s.discount_amount) AS attributed_discount,
    SUM(s.profit) AS attributed_profit,
    AVG(s.discount_pct) AS average_discount_pct
FROM promotion_master p
JOIN sales_promotion_bridge b ON b.promotion_id = p.promotion_id
JOIN sales_data s ON s.sales_key = b.sales_key
GROUP BY p.promotion_id, p.promotion_name
ORDER BY attributed_net_revenue DESC;

-- 4. Zero-sales days
SELECT sales_date, store, product_id, product_name
FROM sales_data
WHERE units_sold = 0
ORDER BY sales_date, store, product_id;

-- 5. Outlier review: injected practice outliers
SELECT *
FROM sales_data
WHERE injected_outlier = 1
ORDER BY net_revenue DESC;

-- 6. Monthly sales trend
SELECT
    TRUNC(sales_date, 'MM') AS sales_month,
    SUM(net_revenue) AS net_revenue,
    SUM(units_sold) AS units_sold,
    SUM(profit) AS profit
FROM sales_data
GROUP BY TRUNC(sales_date, 'MM')
ORDER BY sales_month;

-- 7. Product performance
SELECT product_id, product_name, category,
       SUM(units_sold) AS units_sold,
       SUM(net_revenue) AS net_revenue,
       SUM(discount_amount) AS discount_amount,
       SUM(profit) AS profit
FROM sales_data
GROUP BY product_id, product_name, category
ORDER BY net_revenue DESC;

-- 8. Baseline comparison by product, store and weekday.
-- Baseline is the average non-promotion net revenue for the same product/store/weekday.
WITH baseline AS (
    SELECT product_id, store,
           TO_CHAR(sales_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') AS weekday_name,
           AVG(net_revenue) AS baseline_avg_revenue
    FROM sales_data
    WHERE promotion_flag = 0
    GROUP BY product_id, store,
             TO_CHAR(sales_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH')
),
promo_rows AS (
    SELECT s.sales_key, s.product_id, s.store, s.net_revenue,
           TO_CHAR(s.sales_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') AS weekday_name,
           b.promotion_id
    FROM sales_data s
    JOIN sales_promotion_bridge b ON b.sales_key = s.sales_key
)
SELECT p.promotion_id, p.promotion_name,
       AVG(r.net_revenue) AS avg_promo_revenue,
       AVG(bl.baseline_avg_revenue) AS avg_baseline_revenue,
       ROUND(
         (AVG(r.net_revenue) - AVG(bl.baseline_avg_revenue))
         / NULLIF(AVG(bl.baseline_avg_revenue),0) * 100, 2
       ) AS revenue_uplift_pct
FROM promo_rows r
JOIN baseline bl
  ON bl.product_id = r.product_id
 AND bl.store = r.store
 AND bl.weekday_name = r.weekday_name
JOIN promotion_master p ON p.promotion_id = r.promotion_id
GROUP BY p.promotion_id, p.promotion_name
ORDER BY revenue_uplift_pct DESC;


-- 9. Import validation (run after importing the three CSV files)
SELECT COUNT(*) AS promotion_rows FROM promotion_master;
SELECT COUNT(*) AS sales_rows FROM sales_data;
SELECT COUNT(*) AS bridge_rows FROM sales_promotion_bridge;

-- Expected counts for the supplied source files:
-- PROMOTION_MASTER = 5
-- SALES_DATA = 4344
-- SALES_PROMOTION_BRIDGE = 1752

-- 10. Referential-integrity checks
SELECT COUNT(*) AS bridge_rows_without_sales
FROM sales_promotion_bridge b
LEFT JOIN sales_data s ON s.sales_key = b.sales_key
WHERE s.sales_key IS NULL;

SELECT COUNT(*) AS bridge_rows_without_promotion
FROM sales_promotion_bridge b
LEFT JOIN promotion_master p ON p.promotion_id = b.promotion_id
WHERE p.promotion_id IS NULL;

-- 11. Overall KPI check
SELECT
    SUM(units_sold) AS total_units,
    SUM(gross_revenue) AS gross_revenue,
    SUM(discount_amount) AS total_discount,
    SUM(net_revenue) AS net_revenue,
    SUM(profit) AS total_profit,
    SUM(CASE WHEN units_sold = 0 THEN 1 ELSE 0 END) AS zero_sales_rows,
    SUM(CASE WHEN injected_outlier = 1 THEN 1 ELSE 0 END) AS injected_outlier_rows
FROM sales_data;

-- 12. Advanced profitability by discount band
SELECT CASE
         WHEN discount_pct = 0 THEN '0%'
         WHEN discount_pct <= 5 THEN '>0-5%'
         WHEN discount_pct <= 10 THEN '>5-10%'
         WHEN discount_pct <= 15 THEN '>10-15%'
         WHEN discount_pct <= 20 THEN '>15-20%'
         ELSE '>20%'
       END AS discount_band,
       COUNT(*) AS sales_records,
       SUM(units_sold) AS units_sold,
       SUM(net_revenue) AS net_revenue,
       SUM(discount_amount) AS discount_amount,
       SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(net_revenue), 0), 2) AS profit_margin_pct
FROM sales_data
GROUP BY CASE
         WHEN discount_pct = 0 THEN '0%'
         WHEN discount_pct <= 5 THEN '>0-5%'
         WHEN discount_pct <= 10 THEN '>5-10%'
         WHEN discount_pct <= 15 THEN '>10-15%'
         WHEN discount_pct <= 20 THEN '>15-20%'
         ELSE '>20%'
       END
ORDER BY MIN(discount_pct);

-- 13. Store and category profitability matrix
SELECT store, category,
       SUM(units_sold) AS units_sold,
       SUM(net_revenue) AS net_revenue,
       SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(net_revenue), 0), 2) AS profit_margin_pct
FROM sales_data
GROUP BY store, category
ORDER BY store, profit DESC;

-- 14. Weekday-level promotion comparison
SELECT TO_CHAR(sales_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') AS weekday_name,
       promotion_flag,
       COUNT(*) AS sales_records,
       AVG(net_revenue) AS avg_net_revenue,
       AVG(profit) AS avg_profit,
       AVG(units_sold) AS avg_units
FROM sales_data
GROUP BY TO_CHAR(sales_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH'), promotion_flag
ORDER BY weekday_name, promotion_flag;

-- 15. Campaign-attributed profit and margin (overlap caveat applies)
SELECT p.promotion_id, p.promotion_name,
       COUNT(DISTINCT b.sales_key) AS exposed_records,
       SUM(s.net_revenue) AS attributed_revenue,
       SUM(s.profit) AS attributed_profit,
       ROUND(100 * SUM(s.profit) / NULLIF(SUM(s.net_revenue), 0), 2) AS attributed_profit_margin_pct
FROM promotion_master p
JOIN sales_promotion_bridge b ON b.promotion_id = p.promotion_id
JOIN sales_data s ON s.sales_key = b.sales_key
GROUP BY p.promotion_id, p.promotion_name
ORDER BY attributed_profit DESC;
