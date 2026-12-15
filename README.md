# Olist E-Commerce Business Performance Analysis

An end-to-end data analytics project using **Python**, **PostgreSQL**, and **Power BI** on the [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (~99,441 orders from 2016 to 2018).

---

## 1. Project Overview

Acting as a Data Analyst for Olist (an e-commerce marketplace in Brazil), I profiled and cleaned 9 raw CSV datasets in Python, loaded them into a relational PostgreSQL database (`olist_db`), wrote SQL queries to answer key business questions, and built Power BI visuals to communicate the findings.

### Tools Used
- **Python (Pandas, NumPy):** Data profiling, cleaning, and validation
- **PostgreSQL:** Relational schema (`DDL`), bulk data loading, and SQL analysis (`DQL`)
- **Power BI:** Interactive dashboards connected to PostgreSQL views
- **Git & GitHub:** Version control and documentation

---

## 2. Project Structure

```text
olist_data_analysis/
├── README.md                  # Main project overview, business questions & findings
├── docs/                      # Data dictionary, profiling & preprocessing reports
├── notebooks/
│   ├── data_profiling/        # 9 notebooks profiling raw CSVs
│   └── data_preprocessing/    # 8 notebooks cleaning data & validating outputs
├── scripts/                   # Reusable profiling helpers & PostgreSQL load/check scripts
├── sql/                       # Schema (DDL), business queries & Power BI views
├── powerbi/                   # Power BI Project (Olist_Analysis.pbip)
└── data/                      # Raw & processed CSVs (ignored in Git; download raw from Kaggle)
```

---

## 3. Business Questions & Findings

All SQL queries are saved in [`sql/Business_questions.sql`](sql/Business_questions.sql).

### 1. How are sales and order volumes changing over time? *(Completed — Queries 1–5)*
- **What I checked:** Monthly delivered merchandise sales (`SUM(order_items.price)`), order volume, Average Order Value (AOV), monthly unique customers (`customer_unique_id`), and average orders per active customer per month.
- **Results:**
  - Total delivered merchandise sales: **R\$13,221,498.11** (across 23 months).
  - Sales and order volumes grew strongly through 2017 and stayed high in 2018.
  - **AOV** stayed relatively stable (`~R$137` overall), and **orders per active customer** stayed close to **1.00** each month.
  - Monthly unique customers grew steadily over time.
- **Finding:** Sales growth was mainly driven by **more unique customers placing orders**, rather than customers spending more per order or ordering more frequently in a month.

---

### 2. Which product categories generate the most revenue? *(Completed — Queries 9–11)*
- **What I checked:** Delivered merchandise revenue (`SUM(order_items.price)`, excluding freight) by product category. *(Profit is not calculated because product costs and other expenses are unavailable.)*
- **Results:**
  - **Beauty & Health** ranked #1, contributing **9.327%** of total delivered merchandise revenue.
  - **Watches & Gifts** ranked #2 (**8.820%**), and **Bed, Table & Bath** ranked #3 (**7.741%**).
  - The **top 5 categories** collectively contributed **39.832%** of total revenue.
  - The **top 10 categories** generated **62.431%** of total revenue, while the remaining categories contributed **37.569%**.
- **Finding:** Revenue is spread across multiple categories rather than dominated by a single category, though a relatively small group (the top 10 categories) accounts for ~**62.4%** of delivered merchandise revenue.

---

### 3. Which sellers contribute most to overall sales? *(Pending)*
- *Status: Upcoming — SQL query and findings will be added here.*

---

### 4. How efficiently are orders being delivered across different states? *(Pending)*
- *Status: Upcoming — SQL query and findings will be added here.*

---

### 5. How are delivery delays associated with customer review scores? *(Pending)*
- *Status: Upcoming — SQL query and findings will be added here.*

---

### 6. What patterns can be observed in customer purchasing and repeat purchases? *(Completed — Queries 6–8)*
- **What I checked:** Overall repeat customer rate (`>= 2` delivered orders using `customer_unique_id`), order count distribution, and monthly active vs. new vs. returning customers.
- **Results:**
  - **93,358** total unique customers with delivered orders.
  - **2,801** repeat customers (**3.00%**); **90,557** customers (**97.00%**) placed only 1 delivered order.
  - Most repeat buyers placed exactly 2 orders (**2,573** customers / **2.76%**).
  - Returning customers grew gradually over time (reaching **150–187 per month** in 2018), while new customers remained the vast majority of monthly buyers.
- **Finding:** Olist grew mainly through **new customer acquisition**, while **repeat purchasing remained low (3.00%)**.

---

## 4. Key Data Preprocessing Learnings

Before running SQL analysis, I profiled and cleaned all 9 raw datasets (full details in [`docs/data_preprocessing_report.md`](docs/data_preprocessing_report.md)):
- **Flag instead of drop:** Kept delivered orders with minor timestamp gaps (`8` missing delivery dates, `14` missing approval dates) using boolean flags so revenue and order counts stayed accurate.
- **Deduplicate to 1:1 grain:** Kept the latest review per `order_id` (`551` duplicate/extra rows removed) so joining `orders` with `order_reviews` never double-counts sales.
- **Customer ID trap:** `customer_id` changes on every order; `customer_unique_id` is required to track real repeat customers.
- **Median for skewed coordinates:** Removed exact duplicates and outside-Brazil coordinates in geolocation, then aggregated to 1 row per ZIP prefix using median lat/lng.

---

## 5. Files & Documentation Index

- **Data Dictionary & Examples:** [`docs/datasets_documentation.md`](docs/datasets_documentation.md) | [`docs/example_records.md`](docs/example_records.md)
- **Data Profiling:** [`docs/data_profiling_report.md`](docs/data_profiling_report.md) | [`notebooks/data_profiling/`](notebooks/data_profiling/)
- **Data Preprocessing:** [`docs/data_preprocessing_report.md`](docs/data_preprocessing_report.md) | [`notebooks/data_preprocessing/`](notebooks/data_preprocessing/)
- **PostgreSQL & SQL:** [`sql/README.md`](sql/README.md) | [`sql/schema.sql`](sql/schema.sql) | [`sql/Business_questions.sql`](sql/Business_questions.sql) | [`sql/powerbi_views.sql`](sql/powerbi_views.sql)
- **Power BI Dashboard:** [`powerbi/Olist_Analysis.pbip`](powerbi/Olist_Analysis.pbip)
