"""
Comprehensive validation script for PostgreSQL database 'olist_db'.
Validates:
1. Exact row counts for all 9 tables.
2. Primary Key uniqueness and integrity.
3. Foreign Key referential integrity (zero orphan records).
4. Financial reconciliations across items and payments.
5. Column nullability and quality flags consistency.
"""
import sys
import psycopg2

DB_CONFIG = {
    'host': 'localhost',
    'port': 5000,
    'user': 'postgres',
    'password': 'password',
    'dbname': 'olist_db'
}

EXPECTED_COUNTS = {
    'geolocation': 19015,
    'customers': 99441,
    'sellers': 3095,
    'category_translations': 74,
    'products': 32951,
    'orders': 99441,
    'order_reviews': 98673,
    'order_payments': 103877,
    'order_items': 112650
}

EXPECTED_FINANCIALS = {
    'total_items_price': 13591643.70,
    'total_items_freight': 2251909.54,
    'total_items_gross': 15843553.24,
    'total_payments': 16008872.12
}

def run_validations():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    all_passed = True
    
    print("=" * 70)
    print(" POSTGRESQL 'olist_db' POST-LOAD VALIDATION REPORT")
    print("=" * 70)
    
    # -------------------------------------------------------------
    # 1. TABLE ROW COUNTS
    # -------------------------------------------------------------
    print("\n[CHECK 1] Table Row Counts vs Phase 3 Processed Data:")
    for table, expected in EXPECTED_COUNTS.items():
        cur.execute(f"SELECT COUNT(*) FROM {table};")
        actual = cur.fetchone()[0]
        status = "PASS" if actual == expected else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"  {table:<25} Actual: {actual:>7,} | Expected: {expected:>7,} [{status}]")
        
    # -------------------------------------------------------------
    # 2. PRIMARY KEY UNIQUENESS
    # -------------------------------------------------------------
    print("\n[CHECK 2] Primary Key Uniqueness & Non-Null Checks:")
    pk_checks = [
        ('geolocation', 'geolocation_zip_code_prefix'),
        ('customers', 'customer_id'),
        ('sellers', 'seller_id'),
        ('category_translations', 'product_category_name'),
        ('products', 'product_id'),
        ('orders', 'order_id'),
        ('order_reviews', 'order_id'),
        ('order_payments', 'order_id, payment_sequential'),
        ('order_items', 'order_id, order_item_id')
    ]
    
    for table, pk_cols in pk_checks:
        query = f"""
            SELECT COUNT(*) - COUNT(DISTINCT ({pk_cols})) AS duplicates,
                   COUNT(*) FILTER (WHERE {pk_cols.split(',')[0]} IS NULL) AS null_pks
            FROM {table};
        """
        cur.execute(query)
        dup_count, null_count = cur.fetchone()
        status = "PASS" if dup_count == 0 and null_count == 0 else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"  {table:<25} PK ({pk_cols}) -> Duplicates: {dup_count}, NULLs: {null_count} [{status}]")

    # -------------------------------------------------------------
    # 3. FOREIGN KEY INTEGRITY
    # -------------------------------------------------------------
    print("\n[CHECK 3] Foreign Key Referential Integrity (Zero Orphans):")
    fk_checks = [
        ('products', 'product_category_name', 'category_translations', 'product_category_name'),
        ('orders', 'customer_id', 'customers', 'customer_id'),
        ('order_reviews', 'order_id', 'orders', 'order_id'),
        ('order_payments', 'order_id', 'orders', 'order_id'),
        ('order_items', 'order_id', 'orders', 'order_id'),
        ('order_items', 'product_id', 'products', 'product_id'),
        ('order_items', 'seller_id', 'sellers', 'seller_id')
    ]
    
    for child_tbl, child_fk, parent_tbl, parent_pk in fk_checks:
        query = f"""
            SELECT COUNT(*)
            FROM {child_tbl} c
            LEFT JOIN {parent_tbl} p ON c.{child_fk} = p.{parent_pk}
            WHERE c.{child_fk} IS NOT NULL AND p.{parent_pk} IS NULL;
        """
        cur.execute(query)
        orphan_count = cur.fetchone()[0]
        status = "PASS" if orphan_count == 0 else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"  {child_tbl}.{child_fk} -> {parent_tbl}.{parent_pk} Orphans: {orphan_count} [{status}]")

    # -------------------------------------------------------------
    # 4. FINANCIAL RECONCILIATION
    # -------------------------------------------------------------
    print("\n[CHECK 4] Financial Totals Reconciliation:")
    cur.execute("""
        SELECT 
            ROUND(SUM(price)::numeric, 2) AS total_price,
            ROUND(SUM(freight_value)::numeric, 2) AS total_freight,
            ROUND(SUM(total_item_value)::numeric, 2) AS total_gross
        FROM order_items;
    """)
    tot_price, tot_freight, tot_gross = cur.fetchone()
    
    cur.execute("SELECT ROUND(SUM(payment_value)::numeric, 2) FROM order_payments;")
    tot_payments = cur.fetchone()[0]
    
    financial_results = [
        ('Total Order Items Price', float(tot_price), EXPECTED_FINANCIALS['total_items_price']),
        ('Total Order Items Freight', float(tot_freight), EXPECTED_FINANCIALS['total_items_freight']),
        ('Gross Order Items Value', float(tot_gross), EXPECTED_FINANCIALS['total_items_gross']),
        ('Total Payment Value', float(tot_payments), EXPECTED_FINANCIALS['total_payments'])
    ]
    
    for label, actual, expected in financial_results:
        diff = abs(actual - expected)
        status = "PASS" if diff < 0.05 else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"  {label:<25} Actual: R$ {actual:>12,.2f} | Expected: R$ {expected:>12,.2f} (Diff: {diff:.2f}) [{status}]")

    # -------------------------------------------------------------
    # 5. DATA QUALITY FLAGS & GUARDS
    # -------------------------------------------------------------
    print("\n[CHECK 5] Data Quality Flags & Preparation Invariants:")
    
    # 5.1 Customers Geocoding
    cur.execute("SELECT COUNT(*) FROM customers WHERE is_imputed_geo = TRUE;")
    cust_imputed = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM customers WHERE is_unmapped_geo = TRUE AND customer_lat IS NULL;")
    cust_unmapped = cur.fetchone()[0]
    print(f"  Customers: Imputed Geo = {cust_imputed} (Expected: 220), Unmapped Null Geo = {cust_unmapped} (Expected: 58) [{'PASS' if cust_imputed == 220 and cust_unmapped == 58 else 'FAIL'}]")
    
    # 5.2 Sellers Geocoding
    cur.execute("SELECT COUNT(*) FROM sellers WHERE is_imputed_geo = TRUE;")
    sell_imputed = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM sellers WHERE is_unmapped_geo = TRUE OR seller_lat IS NULL;")
    sell_unmapped = cur.fetchone()[0]
    print(f"  Sellers: Imputed Geo = {sell_imputed} (Expected: 7), Unmapped Null Geo = {sell_unmapped} (Expected: 0) [{'PASS' if sell_imputed == 7 and sell_unmapped == 0 else 'FAIL'}]")

    # 5.3 Payments guards (no zero values, no zero installments)
    cur.execute("SELECT COUNT(*) FROM order_payments WHERE payment_value <= 0 OR payment_installments < 1;")
    invalid_pay = cur.fetchone()[0]
    print(f"  Payments: Invalid Values / Installments <= 0: {invalid_pay} (Expected: 0) [{'PASS' if invalid_pay == 0 else 'FAIL'}]")
    
    # 5.4 Review scores range
    cur.execute("SELECT COUNT(*) FROM order_reviews WHERE review_score NOT BETWEEN 1 AND 5;")
    invalid_reviews = cur.fetchone()[0]
    print(f"  Reviews: Scores Outside [1, 5]: {invalid_reviews} (Expected: 0) [{'PASS' if invalid_reviews == 0 else 'FAIL'}]")

    print("\n" + "=" * 70)
    if all_passed:
        print(" ALL CHECKS PASSED: PostgreSQL database 'olist_db' is 100% verified!")
    else:
        print(" SOME CHECKS FAILED: Please inspect errors above.")
    print("=" * 70)
    
    cur.close()
    conn.close()
    return all_passed

if __name__ == '__main__':
    success = run_validations()
    if not success:
        sys.exit(1)
