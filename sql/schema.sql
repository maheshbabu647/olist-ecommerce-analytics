-- Olist E-Commerce Database Schema (PostgreSQL 15)
-- Creates all 9 cleaned tables with Primary Keys, Foreign Keys, and Indexes.

DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS order_payments CASCADE;
DROP TABLE IF EXISTS order_reviews CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS category_translations CASCADE;
DROP TABLE IF EXISTS sellers CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS geolocation CASCADE;


-- 1. Geolocation: 1 row per unique 5-digit ZIP code prefix
CREATE TABLE geolocation (
    geolocation_zip_code_prefix INT PRIMARY KEY,
    geolocation_lat             NUMERIC(10, 6) NOT NULL,
    geolocation_lng             NUMERIC(10, 6) NOT NULL,
    geolocation_city            VARCHAR(100) NOT NULL,
    geolocation_state           VARCHAR(10) NOT NULL,
    geo_sample_count            INT NOT NULL
);

CREATE INDEX idx_geolocation_city_state
    ON geolocation (geolocation_city, geolocation_state);


-- 2. Customers: 1 row per order-level customer_id (customer_unique_id identifies the person)
CREATE TABLE customers (
    customer_id                 CHAR(32) PRIMARY KEY,
    customer_unique_id          CHAR(32) NOT NULL,
    customer_zip_code_prefix    INT NOT NULL,
    customer_city               VARCHAR(100) NOT NULL,
    customer_state              VARCHAR(10) NOT NULL,
    customer_lat                NUMERIC(10, 6),
    customer_lng                NUMERIC(10, 6),
    is_imputed_geo              BOOLEAN NOT NULL DEFAULT FALSE,
    is_unmapped_geo             BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_customers_unique_id
    ON customers (customer_unique_id);

CREATE INDEX idx_customers_state_city
    ON customers (customer_state, customer_city);

CREATE INDEX idx_customers_zip
    ON customers (customer_zip_code_prefix);


-- 3. Sellers: 1 row per seller
CREATE TABLE sellers (
    seller_id                   CHAR(32) PRIMARY KEY,
    seller_zip_code_prefix      INT NOT NULL,
    seller_city                 VARCHAR(100) NOT NULL,
    seller_state                VARCHAR(10) NOT NULL,
    seller_lat                  NUMERIC(10, 6),
    seller_lng                  NUMERIC(10, 6),
    is_imputed_geo              BOOLEAN NOT NULL DEFAULT FALSE,
    is_unmapped_geo             BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_sellers_state_city
    ON sellers (seller_state, seller_city);

CREATE INDEX idx_sellers_zip
    ON sellers (seller_zip_code_prefix);


-- 4. Category Translations: 1 row per Portuguese category name
CREATE TABLE category_translations (
    product_category_name         VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100) NOT NULL
);


-- 5. Products: 1 row per product SKU
CREATE TABLE products (
    product_id                    CHAR(32) PRIMARY KEY,
    product_category_name         VARCHAR(100) REFERENCES category_translations(product_category_name),
    product_name_lenght           INT,
    product_description_lenght    INT,
    product_photos_qty            INT,
    product_weight_g              NUMERIC(10, 2),
    product_length_cm             NUMERIC(10, 2),
    product_height_cm             NUMERIC(10, 2),
    product_width_cm              NUMERIC(10, 2),
    is_imputed_category           BOOLEAN NOT NULL DEFAULT FALSE,
    is_missing_dimensions         BOOLEAN NOT NULL DEFAULT FALSE,
    is_imputed_weight             BOOLEAN NOT NULL DEFAULT FALSE,
    product_category_name_english VARCHAR(100),
    product_volume_cm3            NUMERIC(12, 2),
    product_density_g_cm3         NUMERIC(12, 4)
);

CREATE INDEX idx_products_category
    ON products (product_category_name);

CREATE INDEX idx_products_category_en
    ON products (product_category_name_english);


-- 6. Orders: 1 row per purchase order
CREATE TABLE orders (
    order_id                      CHAR(32) PRIMARY KEY,
    customer_id                   CHAR(32) NOT NULL REFERENCES customers(customer_id),
    order_status                  VARCHAR(20) NOT NULL,
    order_purchase_timestamp      TIMESTAMP NOT NULL,
    order_approved_at             TIMESTAMP,
    order_delivered_carrier_date  TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP NOT NULL,
    is_delivered_missing_date     BOOLEAN NOT NULL DEFAULT FALSE,
    is_approved_missing           BOOLEAN NOT NULL DEFAULT FALSE,
    is_carrier_before_approval    BOOLEAN NOT NULL DEFAULT FALSE,
    is_delivery_before_carrier    BOOLEAN NOT NULL DEFAULT FALSE,
    approval_lead_time_hours      NUMERIC(10, 2),
    dispatch_turnaround_days      NUMERIC(10, 2),
    carrier_transit_days          NUMERIC(10, 2),
    delivery_duration_days        NUMERIC(10, 2),
    delivery_delay_days           NUMERIC(10, 2),
    is_delivered_on_time          BOOLEAN
);

CREATE INDEX idx_orders_customer_id
    ON orders (customer_id);

CREATE INDEX idx_orders_status
    ON orders (order_status);

CREATE INDEX idx_orders_purchase_timestamp
    ON orders (order_purchase_timestamp);

CREATE INDEX idx_orders_delivered_customer_date
    ON orders (order_delivered_customer_date);


-- 7. Order Reviews: 1 row per order (after deduplication)
CREATE TABLE order_reviews (
    review_id                  CHAR(32) NOT NULL,
    order_id                   CHAR(32) PRIMARY KEY REFERENCES orders(order_id),
    review_score               INT NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title       TEXT,
    review_comment_message     TEXT,
    review_creation_date       TIMESTAMP NOT NULL,
    review_answer_timestamp    TIMESTAMP NOT NULL,
    review_response_time_hours NUMERIC(10, 2),
    is_positive_review         BOOLEAN NOT NULL DEFAULT FALSE,
    is_negative_review         BOOLEAN NOT NULL DEFAULT FALSE,
    is_neutral_review          BOOLEAN NOT NULL DEFAULT FALSE,
    has_comment                BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_reviews_score
    ON order_reviews (review_score);

CREATE INDEX idx_reviews_creation
    ON order_reviews (review_creation_date);


-- 8. Order Payments: 1 row per payment line / installment sequence
CREATE TABLE order_payments (
    order_id             CHAR(32) NOT NULL REFERENCES orders(order_id),
    payment_sequential   INT NOT NULL,
    payment_type         VARCHAR(20) NOT NULL,
    payment_installments INT NOT NULL CHECK (payment_installments >= 1),
    payment_value        NUMERIC(10, 2) NOT NULL CHECK (payment_value > 0),
    installment_amount   NUMERIC(10, 2) NOT NULL,
    is_single_payment    BOOLEAN NOT NULL DEFAULT TRUE,
    is_split_payment     BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE INDEX idx_payments_order_id
    ON order_payments (order_id);

CREATE INDEX idx_payments_type
    ON order_payments (payment_type);


-- 9. Order Items: 1 row per item inside an order
CREATE TABLE order_items (
    order_id            CHAR(32) NOT NULL REFERENCES orders(order_id),
    order_item_id       INT NOT NULL,
    product_id          CHAR(32) NOT NULL REFERENCES products(product_id),
    seller_id           CHAR(32) NOT NULL REFERENCES sellers(seller_id),
    shipping_limit_date TIMESTAMP NOT NULL,
    price               NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    freight_value       NUMERIC(10, 2) NOT NULL CHECK (freight_value >= 0),
    total_item_value    NUMERIC(10, 2) NOT NULL,
    freight_ratio       NUMERIC(6, 4) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE INDEX idx_order_items_order_id
    ON order_items (order_id);

CREATE INDEX idx_order_items_product_id
    ON order_items (product_id);

CREATE INDEX idx_order_items_seller_id
    ON order_items (seller_id);
