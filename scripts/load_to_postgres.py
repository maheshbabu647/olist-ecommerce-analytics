"""
Robust data ingestion script for PostgreSQL 15 (olist_db).
Handles schema application and fast, typed bulk loading.
"""
import os
import sys
import time
import io
import pandas as pd
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

DB_CONFIG = {
    'host': 'localhost',
    'port': 5000,
    'user': 'postgres',
    'password': 'password'
}
TARGET_DB = 'olist_db'

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data', 'processed')
SCHEMA_PATH = os.path.join(BASE_DIR, 'sql', 'schema.sql')

def create_database():
    print(f"Connecting to PostgreSQL on port {DB_CONFIG['port']} to check '{TARGET_DB}'...")
    conn = psycopg2.connect(**DB_CONFIG, dbname='postgres')
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (TARGET_DB,))
    if not cur.fetchone():
        print(f"Creating database '{TARGET_DB}'...")
        cur.execute(f"CREATE DATABASE {TARGET_DB};")
        print(f"Database '{TARGET_DB}' created.")
    else:
        print(f"Database '{TARGET_DB}' exists.")
    cur.close()
    conn.close()

def apply_schema():
    print(f"Applying schema from {SCHEMA_PATH}...")
    conn = psycopg2.connect(**DB_CONFIG, dbname=TARGET_DB)
    cur = conn.cursor()
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    cur.execute(schema_sql)
    conn.commit()
    print("Schema applied successfully.")
    cur.close()
    conn.close()

def clean_and_prepare_df(table_name, df):
    """Ensure dataframe column types match PostgreSQL table expectations."""
    if table_name == 'products':
        for col in ['product_name_lenght', 'product_description_lenght', 'product_photos_qty']:
            df[col] = df[col].astype('Int64')
            
    elif table_name == 'orders':
        # is_delivered_on_time has 1.0, 0.0 and NaN
        df['is_delivered_on_time'] = df['is_delivered_on_time'].map({1.0: 'true', 0.0: 'false', 1: 'true', 0: 'false'})
        
    elif table_name == 'order_reviews':
        # Replace empty strings / nan in text columns with None
        df['review_comment_title'] = df['review_comment_title'].where(pd.notnull(df['review_comment_title']), None)
        df['review_comment_message'] = df['review_comment_message'].where(pd.notnull(df['review_comment_message']), None)

    return df

def load_tables():
    conn = psycopg2.connect(**DB_CONFIG, dbname=TARGET_DB)
    cur = conn.cursor()
    
    table_files = [
        ('geolocation', 'clean_geolocation.csv'),
        ('customers', 'clean_customers.csv'),
        ('sellers', 'clean_sellers.csv'),
        ('category_translations', 'clean_product_category_name_translation.csv'),
        ('products', 'clean_products.csv'),
        ('orders', 'clean_orders.csv'),
        ('order_reviews', 'clean_order_reviews.csv'),
        ('order_payments', 'clean_order_payments.csv'),
        ('order_items', 'clean_order_items.csv')
    ]
    
    total_start = time.time()
    for table_name, filename in table_files:
        filepath = os.path.join(DATA_DIR, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Missing file: {filepath}")
            
        print(f"Processing and loading '{table_name}' from {filename}...")
        t0 = time.time()
        
        df = pd.read_csv(filepath)
        df = clean_and_prepare_df(table_name, df)
        
        # Buffer to CSV format with explicit null representation
        csv_buf = io.StringIO()
        df.to_csv(csv_buf, index=False, na_rep='\\N', header=True)
        csv_buf.seek(0)
        
        cols = ', '.join(f'"{c}"' for c in df.columns)
        copy_query = f"COPY {table_name} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '\\N');"
        
        cur.copy_expert(copy_query, csv_buf)
        conn.commit()
        
        cur.execute(f"SELECT COUNT(*) FROM {table_name};")
        row_count = cur.fetchone()[0]
        print(f"  -> Successfully loaded {row_count:,} rows into '{table_name}' ({time.time() - t0:.2f}s).")

    print(f"\nAll tables loaded successfully in {time.time() - total_start:.2f}s.")
    cur.close()
    conn.close()

if __name__ == '__main__':
    try:
        create_database()
        apply_schema()
        load_tables()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
