-- Olist E-Commerce SQL Analysis (olist_db)
--
-- Module 1: Sales Performance Analysis (BQ1) - Queries 1 to 5
-- Module 2: Customer Behaviour & Repeat Purchases (BQ6) - Queries 6 to 8
-- Module 3: Product & Category Revenue Analysis (BQ2) - Queries 9 to 11


-- ============================================================================
-- MODULE 1: SALES PERFORMANCE ANALYSIS (BQ1)
-- Question: How are sales and order volumes changing over time?
-- ============================================================================


-- Query 1: Monthly delivered merchandise sales
-- Goal: Find total merchandise sales (order_items.price) for delivered orders each month.

SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::date AS sales_month,
    ROUND(SUM(oi.price), 2) AS total_sales

FROM orders AS o

INNER JOIN order_items AS oi
    ON o.order_id = oi.order_id

WHERE o.order_status = 'delivered'

GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)::date
ORDER BY sales_month;


-- Query 2: Monthly delivered order volume
-- Goal: Check how many delivered orders were placed each month.

SELECT
    DATE_TRUNC('month', order_purchase_timestamp)::date AS order_month,
    COUNT(DISTINCT order_id) AS total_orders

FROM orders

WHERE order_status = 'delivered'

GROUP BY DATE_TRUNC('month', order_purchase_timestamp)::date
ORDER BY order_month;


-- Query 3: Monthly Average Order Value (AOV)
-- Goal: Check if customers were spending more per order over time.

WITH monthly_totals AS (
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp)::date AS sales_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(oi.price) AS total_sales

    FROM orders AS o

    INNER JOIN order_items AS oi
        ON o.order_id = oi.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)::date
)

SELECT
    sales_month,
    total_orders,
    ROUND(total_sales, 2) AS total_sales,
    ROUND(total_sales / total_orders, 2) AS avg_order_value

FROM monthly_totals

ORDER BY sales_month;


-- Query 4: Monthly unique customers
-- Goal: Count distinct people (customer_unique_id) placing delivered orders each month.

SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::date AS purchase_month,
    COUNT(DISTINCT c.customer_unique_id) AS unique_customers

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

WHERE o.order_status = 'delivered'

GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)::date
ORDER BY purchase_month;


-- Query 5: Average orders per active customer per month
-- Goal: Check if active customers ordered more frequently within each month.

WITH customer_monthly_orders AS (
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp)::date AS purchase_month,
        c.customer_unique_id,
        COUNT(o.order_id) AS orders_in_month

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    WHERE o.order_status = 'delivered'

    GROUP BY
        DATE_TRUNC('month', o.order_purchase_timestamp)::date,
        c.customer_unique_id
)

SELECT
    purchase_month,
    ROUND(AVG(orders_in_month), 4) AS avg_orders_per_customer

FROM customer_monthly_orders

GROUP BY purchase_month
ORDER BY purchase_month;


-- ============================================================================
-- MODULE 2: CUSTOMER BEHAVIOUR & REPEAT PURCHASES (BQ6)
-- Question: What patterns can be observed in customer purchasing and repeat purchases?
-- ============================================================================


-- Query 6: Overall repeat customer count and percentage
-- Goal: Count how many customers placed at least 2 delivered orders overall.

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

customer_summary AS (
    SELECT
        COUNT(*) AS total_unique_customers,
        SUM(CASE WHEN delivered_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers

    FROM customer_order_counts
)

SELECT
    total_unique_customers,
    repeat_customers,
    ROUND((repeat_customers * 100.0) / total_unique_customers, 2) AS repeat_customer_pct

FROM customer_summary;


-- Query 7: Distribution of customers by delivered order count
-- Goal: See how many customers placed 1 order, 2 orders, 3 orders, etc.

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


-- Query 8: Monthly active, new, and returning customers
-- Goal: Track new vs. returning customers each month.
--   - New: first observed delivered purchase is in this month.
--   - Returning: already had a delivered purchase in an earlier month.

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
)

SELECT
    purchase_month,
    COUNT(*) AS active_customers,
    SUM(CASE WHEN purchase_month = first_purchase_month THEN 1 ELSE 0 END) AS new_customers,
    SUM(CASE WHEN purchase_month > first_purchase_month THEN 1 ELSE 0 END) AS returning_customers

FROM customer_first_month

GROUP BY purchase_month
ORDER BY purchase_month;


-- ============================================================================
-- MODULE 3: PRODUCT & CATEGORY REVENUE ANALYSIS (BQ2)
-- Question: Which product categories generate the most revenue?
-- ============================================================================


-- Query 9: Delivered merchandise revenue by product category
-- Goal: Rank all product categories by total delivered merchandise revenue (order_items.price).

SELECT
    COALESCE(p.product_category_name, 'unknown') AS product_category,
    SUM(oi.price) AS total_product_revenue

FROM products AS p

LEFT JOIN (
    order_items AS oi
    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
        AND o.order_status = 'delivered'
)
    ON p.product_id = oi.product_id

GROUP BY COALESCE(p.product_category_name, 'unknown')
ORDER BY SUM(oi.price) DESC;


-- Query 10: Top 10 product categories by revenue share
-- Goal: Calculate each top category's percentage contribution to total delivered merchandise revenue.

WITH total_revenue AS (
    SELECT
        SUM(COALESCE(oi.price, 0)) AS total_revenue

    FROM order_items AS oi

    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
        AND o.order_status = 'delivered'
),

category_revenue AS (
    SELECT
        COALESCE(p.product_category_name, 'unknown') AS product_category,
        SUM(COALESCE(oi.price, 0)) AS total_category_revenue

    FROM products AS p

    INNER JOIN order_items AS oi
        ON p.product_id = oi.product_id

    INNER JOIN orders AS o
        ON oi.order_id = o.order_id
        AND o.order_status = 'delivered'

    GROUP BY COALESCE(p.product_category_name, 'unknown')
)

SELECT
    cr.product_category,
    ROUND((cr.total_category_revenue / tr.total_revenue) * 100, 3) AS category_revenue_contribution

FROM category_revenue AS cr

CROSS JOIN total_revenue AS tr

ORDER BY category_revenue_contribution DESC
LIMIT 10;


-- Query 11: Combined revenue share of the top 10 categories
-- Goal: Measure what percentage of total delivered merchandise revenue comes from the top 10 categories.

WITH category_revenue AS (
    SELECT
        COALESCE(p.product_category_name, 'unknown') AS product_category,
        SUM(oi.price) AS total_product_revenue

    FROM products AS p

    LEFT JOIN (
        order_items AS oi
        INNER JOIN orders AS o
            ON oi.order_id = o.order_id
            AND o.order_status = 'delivered'
    )
        ON p.product_id = oi.product_id

    GROUP BY COALESCE(p.product_category_name, 'unknown')
    ORDER BY SUM(oi.price) DESC
)

SELECT
    ROUND(
        (
            SELECT SUM(total_product_revenue)
            FROM (
                SELECT total_product_revenue
                FROM category_revenue
                LIMIT 10
            ) AS top_10
        ) * 100.0 / SUM(total_product_revenue),
        3
    ) AS top_10_cat_cont

FROM category_revenue AS cr;

