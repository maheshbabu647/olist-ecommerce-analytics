# Olist E-Commerce — Data Preprocessing Report

**Notebooks:** [`notebooks/data_preprocessing/`](notebooks/data_preprocessing/) (`01` to `08`)  
**Output:** 9 cleaned CSVs in `data/processed/` loaded into PostgreSQL (`olist_db`)

---

## 1. What Data Preprocessing Did

During profiling, I found **13 data issues** (`INV-01` to `INV-13`). In preprocessing, I investigated why each issue happened, decided whether to **flag**, **fix**, or **drop** it, and created clean tables ready for SQL analysis.

---

## 2. How Each Issue Was Handled (Key Learnings)

| Table | Issue Found | What We Learned / Why It Happened | How We Handled It |
|---|---|---|---|
| **Orders** | 8 delivered orders missing delivery date (`INV-01`); 14 missing approval date (`INV-02`) | Small logging gaps on real delivered orders. Dropping them would undercount revenue. | Kept the rows and added flags (`is_delivered_missing_date`, `is_approved_missing`). |
| **Orders** | 1,359 orders with carrier date before approval (`INV-03`); 23 with delivery before carrier (`INV-04`) | Likely weekend/batch timestamp updates. | Kept the rows, added flags, and set impossible negative durations to `NaN` so averages stay accurate. |
| **Order Reviews** | 814 duplicate `review_id` rows and 555 orders with multiple reviews (`INV-05`) | Customers sometimes updated or submitted more than one survey for an order. | Sorted by answer date and kept the **latest review per `order_id`** (dropped 551 extra rows) to keep a 1:1 link with `orders`. |
| **Products** | 610 products missing category/name/photos; 2 missing dimensions (`INV-06`) | Incomplete seller listings. | Filled missing categories with `'outros'` (`other`) and flagged `is_imputed_category` and `is_missing_dimensions`. |
| **Products** | 4 products with `0g` weight (`INV-07`) | Data entry error on `cama_mesa_banho` items. | Replaced `0g` with the category median (`1250g`) and flagged `is_imputed_weight`. |
| **Categories** | 2 categories missing English names (`INV-10`) | `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos` were left out of the translation file. | Added both plus `'outros'` -> `'other'` (74 total translations). |
| **Payments** | 2 rows with `0` installments (`INV-08`) | Payment value matched the order total; `0` was a logging glitch. | Changed `0` installments to `1` so installment math doesn't divide by zero. |
| **Payments** | 6 voucher rows with `R$ 0.00` (`INV-08`) and 3 `not_defined` rows (`INV-09`) | Extra `R$ 0.00` voucher lines on already-paid orders, and 3 canceled `R$ 0.00` orders. | Dropped these 9 placeholder rows (`103,886` -> `103,877` rows). |
| **Geolocation** | 261,831 exact duplicates and ~50+ GPS points per ZIP (`INV-11`) | Raw table has repeated GPS pings; joining directly would multiply customer/seller rows. | Dropped exact duplicates and grouped by ZIP using the **median** lat/lng (`19,015` unique ZIPs). |
| **Geolocation** | 42 rows outside mainland Brazil bounds (`INV-13`) | 11 were valid island points (Fernando de Noronha); 31 were bad coordinates (Europe/US). | Kept Brazil + Fernando de Noronha bounds; recovered 4 ZIPs that lost all points using city/state medians. |
| **Customers & Sellers** | 278 customer rows and 7 seller rows with ZIPs missing from geolocation (`INV-12`) | Newer/rural ZIP prefixes not in the geolocation lookup. | Matched by ZIP first, then fell back to `(city, state)` median (`220` customers, `7` sellers imputed; `58` rural customers flagged `is_unmapped_geo`). |

---

## 3. Clean Tables Produced (`data/processed/`)

| Clean File | Rows | Primary Key | New Columns Added |
|---|---:|---|---|
| `clean_orders.csv` | 99,441 | `order_id` | 4 quality flags, 5 delivery time/delay metrics, `is_delivered_on_time` |
| `clean_order_reviews.csv` | 98,673 | `order_id` | `review_response_time_hours`, sentiment flags, `has_comment` |
| `clean_products.csv` | 32,951 | `product_id` | `product_category_name_english`, 3 flags, `product_volume_cm3`, `product_density_g_cm3` |
| `clean_product_category_name_translation.csv` | 74 | `product_category_name` | — |
| `clean_order_payments.csv` | 103,877 | `(order_id, payment_sequential)` | `installment_amount`, `is_single_payment`, `is_split_payment` |
| `clean_geolocation.csv` | 19,015 | `geolocation_zip_code_prefix` | `geo_sample_count` |
| `clean_customers.csv` | 99,441 | `customer_id` | `customer_lat`, `customer_lng`, `is_imputed_geo`, `is_unmapped_geo` |
| `clean_sellers.csv` | 3,095 | `seller_id` | `seller_lat`, `seller_lng`, `is_imputed_geo`, `is_unmapped_geo` |
| `clean_order_items.csv` | 112,650 | `(order_id, order_item_id)` | `total_item_value`, `freight_ratio` |

---

## 4. Final Verification

All 9 cleaned CSVs were checked in [`08_validate_processed_data.ipynb`](notebooks/data_preprocessing/08_validate_processed_data.ipynb) and again after loading into PostgreSQL (`olist_db`) via [`scripts/validate_database.py`](scripts/validate_database.py):
- **Row counts & Primary Keys:** 100% match, zero duplicates.
- **Foreign Keys:** 0 orphan rows across all relationships.
- **Financial Totals:** Items price `R$ 13,591,643.70`, freight `R$ 2,251,909.54`, payments `R$ 16,008,872.12`.
