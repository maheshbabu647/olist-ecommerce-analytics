# Olist E-Commerce — Data Profiling Summary (Phase 1)

**Tools Used:** Python (Pandas), Jupyter Notebooks ([`notebooks/data_profiling/`](notebooks/data_profiling/)), and [`scripts/profiling_utils.py`](scripts/profiling_utils.py)

---

## 1. What I Checked

Before cleaning or analyzing the data, I profiled all **9 raw CSV files** from the Olist dataset (~99,441 orders from 2016 to 2018). For each table, I checked row/column counts, primary key uniqueness, missing values, duplicates, numeric outliers, text formatting, date ranges, and foreign key matches.

---

## 2. Dataset Summary

| # | Dataset | Rows | Columns | Primary Key | PK Unique? | Full-Row Duplicates | Missing Values | Notebook |
|---|---|---:|:---:|---|:---:|:---:|---|---|
| 1 | `olist_orders_dataset.csv` | 99,441 | 8 | `order_id` | Yes | 0 | 3 date columns (0.16%–2.98%) | [`01_orders`](notebooks/data_profiling/01_orders_profiling.ipynb) |
| 2 | `olist_order_items_dataset.csv` | 112,650 | 7 | `(order_id, order_item_id)` | Yes | 0 | None | [`02_order_items`](notebooks/data_profiling/02_order_items_profiling.ipynb) |
| 3 | `olist_order_payments_dataset.csv` | 103,886 | 5 | `(order_id, payment_sequential)` | Yes | 0 | None | [`03_order_payments`](notebooks/data_profiling/03_order_payments_profiling.ipynb) |
| 4 | `olist_customers_dataset.csv` | 99,441 | 5 | `customer_id` | Yes | 0 | None | [`04_customers`](notebooks/data_profiling/04_customers_profiling.ipynb) |
| 5 | `olist_products_dataset.csv` | 32,951 | 9 | `product_id` | Yes | 0 | 8 columns (0.01%–1.85%) | [`05_products`](notebooks/data_profiling/05_products_profiling.ipynb) |
| 6 | `olist_sellers_dataset.csv` | 3,095 | 4 | `seller_id` | Yes | 0 | None | [`06_sellers`](notebooks/data_profiling/06_sellers_profiling.ipynb) |
| 7 | `olist_order_reviews_dataset.csv` | 99,224 | 7 | `review_id` | No (814 dups) | 0 | 2 comment columns (58.7%–88.3%) | [`07_order_reviews`](notebooks/data_profiling/07_order_reviews_profiling.ipynb) |
| 8 | `olist_geolocation_dataset.csv` | 1,000,163 | 5 | None (multi-point) | N/A | 261,831 (26.2%) | None | [`08_geolocation`](notebooks/data_profiling/08_geolocation_profiling.ipynb) |
| 9 | `product_category_name_translation.csv` | 71 | 2 | `product_category_name` | Yes | 0 | None | [`09_category_translation`](notebooks/data_profiling/09_category_translation_profiling.ipynb) |

---

## 3. Key Notes per Dataset

### 1. Orders (`olist_orders_dataset.csv`)
- **Status breakdown:** 97.02% `delivered` (96,478), with the rest in `shipped`, `canceled`, `unavailable`, `invoiced`, `processing`, `created`, or `approved`.
- **Missing dates:** Most missing dates are on non-delivered orders, but **8 delivered orders** are missing `order_delivered_customer_date` and **14 delivered orders** are missing `order_approved_at`.
- **Date order issues:** 1,359 orders have carrier handover before payment approval, and 23 orders have customer delivery before carrier handover.
- **Date range:** 2016-09-04 to 2018-11-12.

### 2. Order Items (`olist_order_items_dataset.csv`)
- **Basket size:** 112,650 items across 98,666 orders; 88.84% of orders have 1 item (max 21 items).
- **Price & freight:** `price` ranges from R$ 0.85 to R$ 6,729.00 (median R$ 74.99); `freight_value` ranges from R$ 0.00 to R$ 409.68 (383 items have R$ 0.00 freight).

### 3. Order Payments (`olist_order_payments_dataset.csv`)
- **Payment types:** `credit_card` (73.92%), `boleto` (19.04%), `voucher` (5.56%), `debit_card` (1.47%), and 3 rows labeled `not_defined`.
- **Values & installments:** `payment_value` ranges from R$ 0.00 (9 rows) to R$ 13,664.08; 2 rows have 0 installments.

### 4. Customers (`olist_customers_dataset.csv`)
- **Customer IDs:** `customer_id` is unique per order (99,441), while `customer_unique_id` represents real individuals (**96,096** total; 3.12% placed 2+ orders).
- **Location:** Covers all 27 Brazilian states (SP alone is 41.98%). 278 rows (157 distinct ZIP prefixes) are missing from the geolocation table.

### 5. Products (`olist_products_dataset.csv`)
- **Missing metadata:** 610 products (1.85%) are missing category, name length, description length, and photo count together; 2 products are missing weight and dimensions.
- **Zero weight & missing translations:** 4 products have `product_weight_g = 0`, and 2 categories (`pc_gamer` with 3 products, `portateis_cozinha_e_preparadores_de_alimentos` with 10 products) have no English translation.

### 6. Sellers (`olist_sellers_dataset.csv`)
- **Location:** 3,095 sellers across 23 states (59.74% in SP). 7 seller ZIP prefixes are missing from the geolocation table.

### 7. Order Reviews (`olist_order_reviews_dataset.csv`)
- **Duplicates:** `review_id` has 814 duplicate rows, and 555 orders have more than one review.
- **Scores & comments:** Mean score is 4.09/5 (57.78% are 5-star). Comment titles are 88.34% null and messages are 58.70% null.

### 8. Geolocation (`olist_geolocation_dataset.csv`)
- **Duplicates:** 261,831 exact full-row duplicates (26.18%) across 19,015 unique ZIP prefixes.
- **Coordinates:** 42 distinct rows fall outside Brazil's mainland bounding box (11 are valid Fernando de Noronha island points; 31 are coordinate errors).

### 9. Category Translations (`product_category_name_translation.csv`)
- **Coverage:** 71 clean 1:1 Portuguese-to-English pairs; 2 product categories in `products` are missing here (13 products total).

---

## 4. Issues Found to Investigate (Phase 2)

| Issue ID | Table & Column | What I Found | How Many Rows |
|:---:|---|---|---|
| **INV-01** | `orders.order_delivered_customer_date` | Order is marked `delivered` but delivery date is null | 8 orders |
| **INV-02** | `orders.order_approved_at` | Order is marked `delivered` but approval date is null | 14 orders |
| **INV-03** | `orders.order_approved_at`, `order_delivered_carrier_date` | Carrier handover date is earlier than approval date | 1,359 orders |
| **INV-04** | `orders.order_delivered_carrier_date`, `order_delivered_customer_date` | Customer delivery date is earlier than carrier handover date | 23 orders |
| **INV-05** | `order_reviews.review_id`, `order_id` | Duplicate `review_id` values and multiple reviews per `order_id` | 814 duplicate rows; 555 orders |
| **INV-06** | `products` metadata & dimension columns | Missing category/name/description/photos or weight/dimensions together | 610 products (metadata); 2 products (dimensions) |
| **INV-07** | `products.product_weight_g` | Product weight is recorded as 0g | 4 products |
| **INV-08** | `order_payments.payment_value`, `payment_installments` | Payment value is R$ 0.00 or installments is 0 | 9 rows (R$ 0.00); 2 rows (0 installments) |
| **INV-09** | `order_payments.payment_type` | Payment method is labeled `not_defined` | 3 rows |
| **INV-10** | `products.product_category_name` | Category missing from translation table (`pc_gamer`, `portateis_...`) | 13 products (2 categories) |
| **INV-11** | `geolocation` (all columns) | Exact duplicate rows across all 5 columns | 261,831 rows (26.18%) |
| **INV-12** | `customers` & `sellers` ZIP prefixes | ZIP prefixes not found in `geolocation` | 278 customer rows (157 ZIPs); 7 seller rows (7 ZIPs) |
| **INV-13** | `geolocation.geolocation_lat`, `geolocation_lng` | Coordinates outside mainland Brazil bounds | 42 distinct rows (11 island, 31 errors) |

---

## 5. Foreign Key Checks

| Child Table (FK) | Parent Table (PK) | Unmatched Rows | Match Rate |
|---|---|---:|---:|
| `orders.customer_id` | `customers.customer_id` | 0 | 100.00% |
| `order_items.order_id` | `orders.order_id` | 0 | 100.00% |
| `order_items.product_id` | `products.product_id` | 0 | 100.00% |
| `order_items.seller_id` | `sellers.seller_id` | 0 | 100.00% |
| `order_payments.order_id` | `orders.order_id` | 0 | 100.00% |
| `order_reviews.order_id` | `orders.order_id` | 0 | 100.00% |
| `products.product_category_name` | `category_translations.product_category_name` | 13 | 99.96% |
| `customers.customer_zip_code_prefix` | `geolocation.geolocation_zip_code_prefix` | 278 | 99.72% |
| `sellers.seller_zip_code_prefix` | `geolocation.geolocation_zip_code_prefix` | 7 | 99.77% |
