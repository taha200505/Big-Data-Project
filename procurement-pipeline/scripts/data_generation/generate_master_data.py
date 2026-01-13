#!/usr/bin/env python3
"""
Master Data Generator for Moroccan Procurement Pipeline
Generates realistic master data and inserts into PostgreSQL
"""

import psycopg2
from psycopg2.extras import execute_batch
from datetime import datetime, timedelta
import random

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres_admin',
    'user': 'postgres_admin',
    'password': 'supersecure'
}

def get_connection():
    """Create PostgreSQL connection"""
    return psycopg2.connect(**DB_CONFIG)

def verify_master_data():
    """
    Verify that master data exists in PostgreSQL
    Returns counts of essential entities
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    queries = {
        'suppliers': "SELECT COUNT(*) FROM master_data.suppliers",
        'products': "SELECT COUNT(*) FROM master_data.products",
        'supplier_products': "SELECT COUNT(*) FROM master_data.supplier_products",
        'warehouses': "SELECT COUNT(*) FROM master_data.warehouses",
        'inventory_rules': "SELECT COUNT(*) FROM master_data.warehouse_inventory_rules",
        'stores': "SELECT COUNT(*) FROM master_data.stores"
    }
    
    results = {}
    for entity, query in queries.items():
        cursor.execute(query)
        results[entity] = cursor.fetchone()[0]
    
    cursor.close()
    conn.close()
    
    return results

def print_master_data_summary():
    """Print summary of master data"""
    print("=" * 60)
    print("MASTER DATA SUMMARY")
    print("=" * 60)
    
    results = verify_master_data()
    
    for entity, count in results.items():
        status = "✓" if count > 0 else "✗"
        print(f"{status} {entity.replace('_', ' ').title():<30} {count:>5} records")
    
    print("=" * 60)
    
    # Check if we have the minimum required data
    if all(count > 0 for count in results.values()):
        print("✓ All master data tables populated successfully")
        return True
    else:
        print("✗ Some master data tables are empty")
        return False

def get_sample_skus():
    """Get list of available SKUs"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT sku FROM master_data.products ORDER BY sku")
    skus = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return skus

def get_sample_stores():
    """Get list of available stores"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT store_id FROM master_data.stores ORDER BY store_id")
    stores = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return stores

def get_sample_warehouses():
    """Get list of available warehouses"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT warehouse_id FROM master_data.warehouses ORDER BY warehouse_id")
    warehouses = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return warehouses

if __name__ == "__main__":
    print("\n🔍 Verifying Master Data...")
    
    success = print_master_data_summary()
    
    if success:
        print("\n✓ Master data is ready for data generation")
        print("\n📋 Available entities:")
        print(f"   - SKUs: {len(get_sample_skus())}")
        print(f"   - Stores: {len(get_sample_stores())}")
        print(f"   - Warehouses: {len(get_sample_warehouses())}")
    else:
        print("\n✗ Please run the SQL scripts to populate master data:")
        print("   docker exec -i postgres psql -U postgres_admin -d postgres_admin < sql/postgres_sample_data.sql")