# Brazilian E-Commerce (Olist) Datasets

## Overview and Data Architecture

This dataset contains real commercial data from **Olist Store**, the largest department store in Brazilian marketplaces. The data encompasses ~100,000 orders made between **October 2016 and September 2018** across multiple marketplaces in Brazil.

Its multi-table relational structure allows viewing an order from multiple dimensions: order status, price, payment performance, freight logistics, customer location, product attributes, and customer satisfaction reviews.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places (customer_id)"
    ORDERS ||--o{ ORDER_ITEMS : "contains (order_id)"
    ORDERS ||--o{ ORDER_PAYMENTS : "paid via (order_id)"
    ORDERS ||--o{ ORDER_REVIEWS : "evaluated by (order_id)"
    ORDER_ITEMS }o--|| PRODUCTS : "identifies (product_id)"
    ORDER_ITEMS }o--|| SELLERS : "fulfilled by (seller_id)"
    PRODUCTS ||--o{ CATEGORY_TRANSLATION : "categorized by (product_category_name)"
    CUSTOMERS }o--|| GEOLOCATION : "located in (customer_zip_code_prefix)"
    SELLERS }o--|| GEOLOCATION : "located in (seller_zip_code_prefix)"
```

### Data Privacy and Masking

To maintain commercial and individual confidentiality:
- Customer identifiers, seller identifiers, and product identifiers are masked using 32-character hexadecimal MD5 hash strings.
- Exact street addresses and house numbers are omitted; location granularity is preserved at the **5-digit ZIP code prefix**, city, and state level.
- Review texts reflect customer feedback as entered, with names or sensitive contact info omitted or redacted by the platform.

---

## Datasets

### 1. olist_orders_dataset.csv

This dataset serves as the central core of the relational schema. Each record represents a single order transaction placed by a customer. It captures the entire lifecycle timestamps of an order: creation, payment authorization, carrier handover, customer delivery, and estimated delivery.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| order_id | text (UUID) | Unique identifier of the transaction order. |
| customer_id | text (UUID) | Key to the customer dataset. Note: each order has a unique `customer_id`. |
| order_status | categorical | Current status of the order (`delivered`, `shipped`, `canceled`, `unavailable`, `invoiced`, `processing`, `created`, `approved`). |
| order_purchase_timestamp | timestamp | Shows the purchase timestamp in UTC (`YYYY-MM-DD HH:MM:SS`). |
| order_approved_at | timestamp | Shows the payment approval timestamp in UTC. |
| order_delivered_carrier_date | timestamp | The timestamp when the order was handed over to the logistics partner/carrier. |
| order_delivered_customer_date | timestamp | The actual delivery date and time when the customer received the order. |
| order_estimated_delivery_date | timestamp | The estimated delivery date communicated to the customer at purchase time. |

> **Lifecycle Note**: An order generally transitions: `created` &rarr; `approved` &rarr; `processing` &rarr; `invoiced` &rarr; `shipped` &rarr; `delivered`. If an order fails fulfillment or is recalled, it transitions to `unavailable` or `canceled`.

---

### 2. olist_order_items_dataset.csv

An order can consist of one or multiple items, possibly fulfilled by different sellers and containing different products. Each row represents a single product item within an order.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| order_id | text (UUID) | Unique identifier of the order. |
| order_item_id | numeric (integer) | Sequential number identifying the item number included in the same order (1, 2, 3, ...). |
| product_id | text (UUID) | Unique identifier of the product. Links to `olist_products_dataset.csv`. |
| seller_id | text (UUID) | Unique identifier of the seller. Links to `olist_sellers_dataset.csv`. |
| shipping_limit_date | timestamp | The seller shipping limit date to handle the order over to the logistics partner. |
| price | numeric (currency) | Item price in Brazilian Real (BRL / R$). |
| freight_value | numeric (currency) | Item freight cost in Brazilian Real (BRL / R$). |

> **Calculation Note**: The total basket price of an order is $\sum(\text{price}) + \sum(\text{freight\_value})$ across all corresponding `order_item_id` rows for that `order_id`.

---

### 3. olist_order_payments_dataset.csv

This dataset details how an order was paid. An order can be settled using multiple payment methods (e.g., combining a voucher with a credit card, or splitting across multiple credit cards).

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| order_id | text (UUID) | Unique identifier of the order. |
| payment_sequential | numeric (integer) | A sequence number indicating the order in which payments were processed for split transactions (1, 2, 3, ...). |
| payment_type | categorical | Method of payment: `credit_card`, `boleto` (bank slip), `voucher`, `debit_card`, or `not_defined`. |
| payment_installments | numeric (integer) | Number of installments chosen by the customer (typically 1 to 24 for credit cards; 1 for voucher/boleto). |
| payment_value | numeric (currency) | Transaction payment amount in Brazilian Real (BRL / R$). |

---

### 4. olist_order_reviews_dataset.csv

After an order is completed or the estimated delivery date passes, the customer receives a satisfaction survey via email. Customers rate their experience from 1 to 5 and may leave comments.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| review_id | text (UUID) | Unique identifier of the review. |
| order_id | text (UUID) | Unique identifier of the reviewed order. |
| review_score | numeric (integer) | Customer satisfaction score ranging from 1 (lowest) to 5 (highest). |
| review_comment_title | text | Title or heading of the customer comment (often empty if user only leaves star rating). |
| review_comment_message | text | Text body of the review written by the customer. |
| review_creation_date | timestamp | Date the satisfaction survey was sent to the customer (`YYYY-MM-DD 00:00:00`). |
| review_answer_timestamp | timestamp | Timestamp when the customer completed and submitted the review survey. |

---

### 5. olist_customers_dataset.csv

This dataset contains customer location information. It is crucial for understanding repeat purchase behavior and geographic distribution.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| customer_id | text (UUID) | Key to the orders dataset. Each order has a unique `customer_id`. |
| customer_unique_id | text (UUID) | Unique identifier of the physical customer/person. Allows tracking repeat buyers who place multiple orders. |
| customer_zip_code_prefix | numeric (integer) | First 5 digits of customer zip code (Brazilian CEP prefix). Links to `olist_geolocation_dataset.csv`. |
| customer_city | text | Customer city name (e.g., `sao paulo`, `curitiba`, `passira`). |
| customer_state | text (2-letter code)| Brazilian state abbreviation (e.g., `SP`, `RJ`, `MG`, `PE`). |

> **Key Distinction**:
> - `customer_id` = Per-order token assigned to the purchase session.
> - `customer_unique_id` = Persistent customer profile identity across all their orders.

---

### 6. olist_products_dataset.csv

This dataset records technical specifications and category classifications for each product sold through Olist.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| product_id | text (UUID) | Unique identifier of the product. |
| product_category_name | categorical (text) | Category name in Brazilian Portuguese (e.g., `beleza_saude`, `ferramentas_jardim`). |
| product_name_lenght | numeric (integer) | Character count of the published product name. |
| product_description_lenght | numeric (integer) | Character count of the published product description text. |
| product_photos_qty | numeric (integer) | Number of product photos published in the marketplace listing. |
| product_weight_g | numeric (integer) | Weight of the product packaged for shipping (in grams). |
| product_length_cm | numeric (integer) | Length of the product package (in centimeters). |
| product_height_cm | numeric (integer) | Height of the product package (in centimeters). |
| product_width_cm | numeric (integer) | Width of the product package (in centimeters). |

---

### 7. olist_sellers_dataset.csv

This dataset contains information regarding merchants and sellers who fulfill orders placed through the Olist platform.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| seller_id | text (UUID) | Unique identifier of the seller/merchant. |
| seller_zip_code_prefix | numeric (integer) | First 5 digits of the seller's postal code (CEP prefix). Links to `olist_geolocation_dataset.csv`. |
| seller_city | text | City where the seller is located (e.g., `sao bernardo do campo`). |
| seller_state | text (2-letter code)| Brazilian state abbreviation where the seller operates (e.g., `SP`, `PR`). |

---

### 8. olist_geolocation_dataset.csv

This dataset maps Brazilian ZIP code prefixes (CEP) to geographic coordinates (latitude and longitude), city, and state names.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| geolocation_zip_code_prefix | numeric (integer) | First 5 digits of postal code (CEP). |
| geolocation_lat | numeric (float) | Latitude coordinate in decimal degrees. |
| geolocation_lng | numeric (float) | Longitude coordinate in decimal degrees. |
| geolocation_city | text | City name associated with the coordinate point. |
| geolocation_state | text (2-letter code)| Brazilian state abbreviation. |

> **Note**: A single 5-digit ZIP prefix may contain multiple coordinate points representing different streets or delivery zones within the same postal sector. For mapping, analysts typically aggregate by calculating mean coordinates per `geolocation_zip_code_prefix`.

---

### 9. product_category_name_translation.csv

A reference dictionary that translates Portuguese category names into English.

| **Feature** | **Type** | **Description** |
|:---|:---|:---|
| product_category_name | text | Category name in Portuguese (matches `olist_products_dataset.csv`). |
| product_category_name_english | text | English translation of the category name. |
