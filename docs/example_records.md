# Example Records

This document shows an end-to-end example tracing all relational records associated with **Order ID `4b302339bcd1d3aaeb9b3cde326326f2`**.

### Narrative Summary

1. **The Order & Customer**:
   - The transaction was initiated on **2018-04-19 01:21:08** by customer `329b7eb09d495661adbfb762e90eac15` (persistent user `e4834c6feedd40a5d115c5734e0aa7e8`), residing in **Passira, Pernambuco (PE)** (postal code prefix `55650`).
   - The order payment was approved within 9 minutes (**2018-04-19 01:30:23**), dispatched to the carrier on **2018-04-21 00:11:53**, and finally delivered to the customer on **2018-06-08 02:16:58**.
   - The initial delivery estimate provided at checkout was **2018-05-24 00:00:00**.

2. **Items, Products & Seller**:
   - The order contains **two distinct items** (`order_item_id` 1 and 2):
     - Item 1: Product `2de5c479fb0c490a0f2a2f3ab36e71b6` priced at **R$ 174.99** with freight of **R$ 43.37**.
     - Item 2: Product `9bf49e13f79afe62919c79d125d81cf8` priced at **R$ 199.99** with freight of **R$ 43.37**.
   - Both items were supplied by the same seller (`dfc5fb7259bb2b599ca565e6e9448f0f`) located in **São Bernardo do Campo, São Paulo (SP)**.
   - Both products belong to the category **`ferramentas_jardim`**, translated to **`garden_tools`** in the English translation table. Product packages weighed 1,050g and 1,150g respectively.

3. **Payments**:
   - The total order amount was **R$ 461.72** (Item prices: $174.99 + 199.99 = 374.98$; Freights: $43.37 + 43.37 = 86.74$; Total = $374.98 + 86.74 = \text{R\$} 461.72$).
   - The customer paid via **two split credit card transactions**:
     - Payment sequential 1: **R$ 428.11** divided across 9 installments.
     - Payment sequential 2: **R$ 33.61** divided across 2 installments.
     - Total payments = $428.11 + 33.61 = \text{R\$} 461.72$, exactly balancing the order invoice.

4. **Review & Satisfaction**:
   - The customer evaluated the transaction with a **4-star rating** (`review_score = 4`).
   - The customer entered the comment title *"Recomendo as compras"* and wrote *"Recebi os produtos dentro do prazo. Obrigado!"*.
   - The survey was answered on **2018-05-26 13:28:18**.

5. **Logistics & Geolocation**:
   - The geographic link traces the shipment journey from southeastern Brazil (Seller: São Bernardo do Campo, SP, ZIP prefix `9780`, coordinates $\approx -23.72, -46.54$) to northeastern Brazil (Customer: Passira, PE, ZIP prefix `55650`, coordinates $\approx -7.98, -35.58$).

---

## Data in olist_orders_dataset.csv

| order_id | customer_id | order_status | order_purchase_timestamp | order_approved_at | order_delivered_carrier_date | order_delivered_customer_date | order_estimated_delivery_date |
|:---|:---|:---|:---|:---|:---|:---|:---|
| 4b302339bcd1d3aaeb9b3cde326326f2 | 329b7eb09d495661adbfb762e90eac15 | delivered | 2018-04-19 01:21:08 | 2018-04-19 01:30:23 | 2018-04-21 00:11:53 | 2018-06-08 02:16:58 | 2018-05-24 00:00:00 |

## Data in olist_customers_dataset.csv

| customer_id | customer_unique_id | customer_zip_code_prefix | customer_city | customer_state |
|:---|:---|:---|:---|:---|
| 329b7eb09d495661adbfb762e90eac15 | e4834c6feedd40a5d115c5734e0aa7e8 | 55650 | passira | PE |

## Data in olist_order_items_dataset.csv

| order_id | order_item_id | product_id | seller_id | shipping_limit_date | price | freight_value |
|:---|:---|:---|:---|:---|:---|:---|
| 4b302339bcd1d3aaeb9b3cde326326f2 | 1 | 2de5c479fb0c490a0f2a2f3ab36e71b6 | dfc5fb7259bb2b599ca565e6e9448f0f | 2018-04-25 01:30:23 | 174.99 | 43.37 |
| 4b302339bcd1d3aaeb9b3cde326326f2 | 2 | 9bf49e13f79afe62919c79d125d81cf8 | dfc5fb7259bb2b599ca565e6e9448f0f | 2018-04-25 01:30:23 | 199.99 | 43.37 |

## Data in olist_order_payments_dataset.csv

| order_id | payment_sequential | payment_type | payment_installments | payment_value |
|:---|:---|:---|:---|:---|
| 4b302339bcd1d3aaeb9b3cde326326f2 | 1 | credit_card | 9 | 428.11 |
| 4b302339bcd1d3aaeb9b3cde326326f2 | 2 | credit_card | 2 | 33.61 |

## Data in olist_order_reviews_dataset.csv

| review_id | order_id | review_score | review_comment_title | review_comment_message | review_creation_date | review_answer_timestamp |
|:---|:---|:---|:---|:---|:---|:---|
| 50386c7a98c71c4014fe96357b4dba2c | 4b302339bcd1d3aaeb9b3cde326326f2 | 4 | Recomendo as compras | Recebi os produtos dentro do prazo.<br>Obrigado! | 2018-05-26 00:00:00 | 2018-05-26 13:28:18 |

## Data in olist_products_dataset.csv

| product_id | product_category_name | product_name_lenght | product_description_lenght | product_photos_qty | product_weight_g | product_length_cm | product_height_cm | product_width_cm |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| 2de5c479fb0c490a0f2a2f3ab36e71b6 | ferramentas_jardim | 56.0 | 511.0 | 6.0 | 1050.0 | 22.0 | 21.0 | 16.0 |
| 9bf49e13f79afe62919c79d125d81cf8 | ferramentas_jardim | 47.0 | 417.0 | 4.0 | 1150.0 | 22.0 | 21.0 | 16.0 |

## Data in olist_sellers_dataset.csv

| seller_id | seller_zip_code_prefix | seller_city | seller_state |
|:---|:---|:---|:---|
| dfc5fb7259bb2b599ca565e6e9448f0f | 9780 | sao bernardo do campo | SP |

## Data in olist_geolocation_dataset.csv

### Customer Location Samples (ZIP: 55650 - Passira, PE)

| geolocation_zip_code_prefix | geolocation_lat | geolocation_lng | geolocation_city | geolocation_state |
|:---|:---|:---|:---|:---|
| 55650 | -7.977456202295261 | -35.58090828358349 | passira | PE |
| 55650 | -7.974520989526955 | -35.58053388466852 | passira | PE |

### Seller Location Samples (ZIP: 9780 - São Bernardo do Campo, SP)

| geolocation_zip_code_prefix | geolocation_lat | geolocation_lng | geolocation_city | geolocation_state |
|:---|:---|:---|:---|:---|
| 9780 | -23.71688471949829 | -46.54199108267673 | sao bernardo do campo | SP |
| 9780 | -23.71751397310845 | -46.53807028971694 | sao bernardo do campo | SP |

## Data in product_category_name_translation.csv

| product_category_name | product_category_name_english |
|:---|:---|
| ferramentas_jardim | garden_tools |
