# Olist PostgreSQL Database (`olist_db`) — User & Query Guide

This guide provides everything you need to connect to PostgreSQL, explore the schema, and write high-performance analytical queries to answer Olist business questions.

---

## 1. Connection Details & Environment

The database is live, fully populated with the prepared Phase 3 datasets, and verified with 100% referential integrity and zero orphan records.

| Parameter | Value |
| :--- | :--- |
| **Host** | `localhost` |
| **Port** | `5000` *(PostgreSQL 15)* |
| **Database Name** | `olist_db` |
| **Username** | `postgres` |
| **Password** | `password` |
| **Connection URL** | `postgresql://postgres:password@localhost:5000/olist_db` |

### Recommended Clients:
- **DBeaver / pgAdmin / DataGrip**: Create a new PostgreSQL connection using the parameters above.
- **VSCode Extension**: *PostgreSQL* or *SQLTools* connected to port `5000`.
- **Command Line (psql)**:
  ```bash
  psql -h localhost -p 5000 -U postgres -d olist_db
  ```

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    category_translations ||--o{ products : "categorizes"
    customers ||--o{ orders : "places"
    orders ||--|| order_reviews : "receives (1:1 post-dedup)"
    orders ||--o{ order_payments : "paid via (1:N)"
    orders ||--o{ order_items : "contains (1:N)"
    products ||--o{ order_items : "purchased in"
    sellers ||--o{ order_items : "fulfills"
    geolocation ||--o{ customers : "reference lookup"
    geolocation ||--o{ sellers : "reference lookup"

    customers {
        char(32) customer_id PK
        char(32) customer_unique_id "Human Individual ID"
        int customer_zip_code_prefix
        varchar customer_city
        varchar customer_state
        numeric customer_lat
        numeric customer_lng
        boolean is_imputed_geo
        boolean is_unmapped_geo
    }

    orders {
        char(32) order_id PK
        char(32) customer_id FK
        varchar order_status
        timestamp order_purchase_timestamp
        timestamp order_approved_at
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
        boolean is_delivered_missing_date
        boolean is_approved_missing
        boolean is_carrier_before_approval
        boolean is_delivery_before_carrier
        numeric approval_lead_time_hours
        numeric dispatch_turnaround_days
        numeric carrier_transit_days
        numeric delivery_duration_days
        numeric delivery_delay_days
        boolean is_delivered_on_time
    }

    order_items {
        char(32) order_id PK, FK
        int order_item_id PK
        char(32) product_id FK
        char(32) seller_id FK
        timestamp shipping_limit_date
        numeric price
        numeric freight_value
        numeric total_item_value
        numeric freight_ratio
    }

    order_payments {
        char(32) order_id PK, FK
        int payment_sequential PK
        varchar payment_type
        int payment_installments
        numeric payment_value
        numeric installment_amount
        boolean is_single_payment
        boolean is_split_payment
    }

    order_reviews {
        char(32) order_id PK, FK
        char(32) review_id
        int review_score
        text review_comment_title
        text review_comment_message
        timestamp review_creation_date
        timestamp review_answer_timestamp
        numeric review_response_time_hours
        boolean is_positive_review
        boolean is_negative_review
        boolean is_neutral_review
        boolean has_comment
    }

    products {
        char(32) product_id PK
        varchar product_category_name FK
        varchar product_category_name_english
        int product_name_lenght
        int product_description_lenght
        int product_photos_qty
        numeric product_weight_g
        numeric product_length_cm
        numeric product_height_cm
        numeric product_width_cm
        boolean is_imputed_category
        boolean is_missing_dimensions
        boolean is_imputed_weight
        numeric product_volume_cm3
        numeric product_density_g_cm3
    }

    category_translations {
        varchar product_category_name PK
        varchar product_category_name_english
    }

    sellers {
        char(32) seller_id PK
        int seller_zip_code_prefix
        varchar seller_city
        varchar seller_state
        numeric seller_lat
        numeric seller_lng
        boolean is_imputed_geo
        boolean is_unmapped_geo
    }

    geolocation {
        int geolocation_zip_code_prefix PK
        numeric geolocation_lat
        numeric geolocation_lng
        varchar geolocation_city
        varchar geolocation_state
        int geo_sample_count
    }
```

---

## 3. Verified Post-Load Table Inventory

| Table Name | Row Count | Primary Key | Foreign Keys | Table Grain |
| :--- | :---: | :--- | :--- | :--- |
| `geolocation` | 19,015 | `geolocation_zip_code_prefix` | None | 1 row per unique 5-digit ZIP code |
| `customers` | 99,441 | `customer_id` | None | 1 row per customer order key |
| `sellers` | 3,095 | `seller_id` | None | 1 row per seller / merchant |
| `category_translations` | 74 | `product_category_name` | None | 1 row per Portuguese category name |
| `products` | 32,951 | `product_id` | `product_category_name` &rarr; `category_translations` | 1 row per SKU / product |
| `orders` | 99,441 | `order_id` | `customer_id` &rarr; `customers` | 1 row per order transaction header |
| `order_reviews` | 98,673 | `order_id` | `order_id` &rarr; `orders` | 1 row per order (strict 1:1 post-dedup) |
| `order_payments` | 103,877 | `(order_id, payment_sequential)` | `order_id` &rarr; `orders` | 1 row per payment line / installment |
| `order_items` | 112,650 | `(order_id, order_item_id)` | `order_id`, `product_id`, `seller_id` | 1 row per line item |

---

## 4. Business Metric Definitions (Item 4 on Checklist)

When querying, adhere to the following precise population, grain, and inclusion rules:

### 1. Sales Performance & Revenue
- **Gross Merchandise Value (GMV)**:
  - **Definition**: Total value of merchandise transacted.
  - **Calculation**: `SUM(price)` from `order_items`.
  - **Population Filter**: For realized sales, filter `order_status = 'delivered'`. For overall marketplace platform volume, include all valid non-cancelled orders (`order_status NOT IN ('canceled', 'unavailable')`).
- **Gross Revenue**: `SUM(total_item_value)` = `SUM(price + freight_value)`.
- **Average Order Value (AOV)**:
  - **Grain**: Order level (`order_id`).
  - **Formula**: `SUM(price) / COUNT(DISTINCT order_id)`.
- **Items Per Order**: `COUNT(order_item_id)::float / COUNT(DISTINCT order_id)`.

### 2. Product & Category Performance
- **Primary Category Name**: Use `products.product_category_name_english` (cleanly translated for all 74 categories including the 3 previously missing ones).
- **Metric Grain**: Category or Product (`product_id`).
- **Revenue**: `SUM(i.price)`.
- **Average Selling Price (ASP)**: `ROUND(AVG(i.price), 2)`.
- **Heavy / Bulky Items**: Products where `product_weight_g > 5000` or `product_volume_cm3 > 30000`.

### 3. Customer Retention & Repeat Purchases
- **Customer Identifier Caution**:
  - `customer_id` is a transaction-level token (unique per order).
  - **MUST USE `customer_unique_id`** to identify the real human individual across time.
- **Repeat Customer Definition**: A `customer_unique_id` with `COUNT(DISTINCT o.order_id) >= 2`.
- **Repeat Purchase Rate**:
  $$\text{Repeat Rate} = \frac{\text{Count of unique customers with } \ge 2 \text{ orders}}{\text{Total unique customers}}$$
- **Order Cohort**: Determined by `DATE_TRUNC('month', MIN(o.order_purchase_timestamp))` grouped by `customer_unique_id`.

### 4. Seller Performance
- **Metric Grain**: `seller_id`.
- **Order Dispatch Speed**: `AVG(o.dispatch_turnaround_days)` = Days from purchase/approval until carrier handoff.
- **Late Dispatch Rate**: Percentage of items dispatched after `shipping_limit_date`.

### 5. Delivery Performance
- **Population**: Delivered orders with recorded delivery timestamps:
  ```sql
  WHERE order_status = 'delivered' 
    AND order_delivered_customer_date IS NOT NULL
  ```
- **On-Time Delivery Rate**:
  $$\text{On-Time Rate} = \frac{\text{COUNT(*) FILTER (WHERE is_delivered_on_time = TRUE)}}{\text{COUNT(*)}}$$
- **Delivery Duration**: `delivery_duration_days` (Purchase to Customer delivery).
- **Carrier Transit Days**: `carrier_transit_days` (Carrier pickup to Customer delivery).
- **Delivery Delay**: `delivery_delay_days` (Actual delivery date minus Estimated delivery date). Positive values indicate late delivery.

### 6. Customer Satisfaction (Reviews)
- **Metric Grain**: `order_id` (1:1 relationship with `orders`).
- **Average Review Score (CSAT)**: `ROUND(AVG(review_score), 2)`.
- **Positive Sentiment Rate**: `COUNT(*) FILTER (WHERE is_positive_review) / COUNT(*)::float` (Score 4 or 5).
- **Negative Sentiment Rate**: `COUNT(*) FILTER (WHERE is_negative_review) / COUNT(*)::float` (Score 1 or 2).

---

## 5. Starter SQL Templates for Your Analysis

Here are ready-to-run SQL templates demonstrating CTEs, window functions, and aggregations that you can build on:

### A. Monthly Sales & Revenue Trend
```sql
SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp)::date AS sales_month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(i.order_item_id) AS total_items_sold,
    ROUND(SUM(i.price)::numeric, 2) AS total_item_sales,
    ROUND(SUM(i.freight_value)::numeric, 2) AS total_freight,
    ROUND(SUM(i.total_item_value)::numeric, 2) AS gross_revenue,
    ROUND(AVG(i.price)::numeric, 2) AS avg_item_price,
    ROUND((SUM(i.price) / COUNT(DISTINCT o.order_id))::numeric, 2) AS aov
FROM orders o
JOIN order_items i ON o.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY 1;
```

### B. Top 10 Product Categories by Revenue
```sql
SELECT 
    p.product_category_name_english AS category,
    COUNT(DISTINCT o.order_id) AS order_count,
    COUNT(i.order_item_id) AS items_sold,
    ROUND(SUM(i.price)::numeric, 2) AS total_sales,
    ROUND(AVG(i.price)::numeric, 2) AS avg_unit_price,
    ROUND(100.0 * SUM(i.price) / SUM(SUM(i.price)) OVER (), 2) AS pct_of_total_sales
FROM order_items i
JOIN products p ON i.product_id = p.product_id
JOIN orders o ON i.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY total_sales DESC
LIMIT 10;
```

### C. Customer Repeat Purchase Rate & Frequency
```sql
WITH customer_orders AS (
    SELECT 
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        MIN(o.order_purchase_timestamp) AS first_order_date,
        MAX(o.order_purchase_timestamp) AS last_order_date
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT 
    COUNT(*) AS total_customers,
    COUNT(*) FILTER (WHERE order_count = 1) AS one_time_customers,
    COUNT(*) FILTER (WHERE order_count >= 2) AS repeat_customers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE order_count >= 2) / COUNT(*), 2) AS repeat_customer_rate_pct
FROM customer_orders;
```

### D. On-Time Delivery Rate & Average Delay by Customer State
```sql
SELECT 
    c.customer_state,
    COUNT(*) AS delivered_orders,
    COUNT(*) FILTER (WHERE o.is_delivered_on_time = TRUE) AS on_time_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE o.is_delivered_on_time = TRUE) / COUNT(*), 2) AS on_time_rate_pct,
    ROUND(AVG(o.delivery_duration_days)::numeric, 2) AS avg_delivery_days,
    ROUND(AVG(o.carrier_transit_days)::numeric, 2) AS avg_transit_days,
    ROUND(AVG(o.delivery_delay_days)::numeric, 2) AS avg_delay_days
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered' 
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
ORDER BY delivered_orders DESC;
```

### E. Impact of Delivery Punctuality on Review Score
```sql
SELECT 
    CASE 
        WHEN o.delivery_delay_days <= 0 THEN 'Delivered On-Time / Early'
        WHEN o.delivery_delay_days BETWEEN 0.01 AND 3.0 THEN 'Slight Delay (1-3 Days)'
        WHEN o.delivery_delay_days BETWEEN 3.01 AND 7.0 THEN 'Moderate Delay (4-7 Days)'
        ELSE 'Severe Delay (> 7 Days)'
    END AS delivery_performance,
    COUNT(r.review_score) AS review_count,
    ROUND(AVG(r.review_score)::numeric, 2) AS avg_review_score,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.review_score >= 4) / COUNT(*), 2) AS positive_review_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.review_score <= 2) / COUNT(*), 2) AS negative_review_pct
FROM orders o
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered' 
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY 1
ORDER BY avg_review_score DESC;
```
