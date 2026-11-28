-- Power BI Views for Olist E-Commerce Analysis (olist_db)
-- Pre-aggregated views used by Power BI Desktop for BQ1 and BQ6 visuals.


-- 1. Monthly Sales Performance (covers Queries 1 to 5)
CREATE OR REPLACE VIEW vw_monthly_sales_performance AS
WITH monthly_orders AS (
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp)::date AS sales_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
        SUM(oi.price) AS raw_total_sales

    FROM orders AS o

    INNER JOIN customers AS c
        ON o.customer_id = c.customer_id

    INNER JOIN order_items AS oi
        ON o.order_id = oi.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)::date
),

customer_monthly_freq AS (
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp)::date AS sales_month,
        c.customer_unique_id,
        COUNT(o.order_id) AS orders_in_month

    FROM orders AS o

    INNER JOIN customers AS c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'

    GROUP BY
        DATE_TRUNC('month', o.order_purchase_timestamp)::date,
        c.customer_unique_id
),

monthly_avg_freq AS (
    SELECT
        sales_month,
        ROUND(AVG(orders_in_month), 4) AS avg_orders_per_customer

    FROM customer_monthly_freq

    GROUP BY sales_month
)

SELECT
    mo.sales_month,
    mo.total_orders,
    mo.unique_customers,
    ROUND(mo.raw_total_sales, 2) AS total_sales,
    ROUND(mo.raw_total_sales / mo.total_orders, 2) AS avg_order_value,
    mf.avg_orders_per_customer

FROM monthly_orders AS mo

INNER JOIN monthly_avg_freq AS mf
    ON mo.sales_month = mf.sales_month

ORDER BY mo.sales_month;


-- 2. Overall Repeat Customer Summary (covers Query 6)
CREATE OR REPLACE VIEW vw_repeat_customer_summary AS
WITH customer_order_counts AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS delivered_orders

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
),

customer_totals AS (
    SELECT
        COUNT(*) AS total_unique_customers,
        SUM(CASE WHEN delivered_orders = 1 THEN 1 ELSE 0 END) AS one_time_customers,
        SUM(CASE WHEN delivered_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers

    FROM customer_order_counts
)

SELECT
    total_unique_customers,
    one_time_customers,
    repeat_customers,
    ROUND((repeat_customers * 100.0) / total_unique_customers, 2) AS repeat_customer_pct

FROM customer_totals;


-- 3. Customer Order Count Distribution (covers Query 7)
CREATE OR REPLACE VIEW vw_customer_order_distribution AS
WITH customer_order_counts AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS delivered_orders

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
),

order_count_groups AS (
    SELECT
        delivered_orders,
        COUNT(*) AS customers

    FROM customer_order_counts

    GROUP BY delivered_orders
),

total_customers AS (
    SELECT
        SUM(customers) AS all_customers

    FROM order_count_groups
)

SELECT
    g.delivered_orders,
    g.customers,
    ROUND((g.customers * 100.0) / t.all_customers, 2) AS customer_pct

FROM order_count_groups AS g

CROSS JOIN total_customers AS t

ORDER BY g.delivered_orders;


-- 4. Monthly Active, New, and Returning Customers (covers Query 8)
CREATE OR REPLACE VIEW vw_monthly_new_vs_returning_customers AS
WITH customer_months AS (
    SELECT DISTINCT
        c.customer_unique_id,
        DATE_TRUNC('month', o.order_purchase_timestamp)::date AS purchase_month

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    WHERE o.order_status = 'delivered'
),

customer_first_month AS (
    SELECT
        customer_unique_id,
        purchase_month,
        MIN(purchase_month) OVER (PARTITION BY customer_unique_id) AS first_purchase_month

    FROM customer_months
),

monthly_counts AS (
    SELECT
        purchase_month,
        COUNT(*) AS active_customers,
        SUM(CASE WHEN purchase_month = first_purchase_month THEN 1 ELSE 0 END) AS new_customers,
        SUM(CASE WHEN purchase_month > first_purchase_month THEN 1 ELSE 0 END) AS returning_customers

    FROM customer_first_month

    GROUP BY purchase_month
)

SELECT
    purchase_month,
    active_customers,
    new_customers,
    returning_customers,
    ROUND((returning_customers * 100.0) / active_customers, 2) AS returning_customer_pct

FROM monthly_counts

ORDER BY purchase_month;
