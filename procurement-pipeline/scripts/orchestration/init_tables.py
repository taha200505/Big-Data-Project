#!/usr/bin/env python3
"""
Initialize Hive tables via Trino
Creates all necessary tables for the procurement pipeline
"""

import subprocess
import time
import sys

def execute_trino_query(query, catalog='hive', schema='procurement'):
    """Execute Trino query"""
    cmd = ['docker', 'exec', 'trino', 'trino', '--catalog', catalog, '--schema', schema, '--execute', query]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr
    except subprocess.TimeoutExpired:
        return False, "Query timed out"

def wait_for_trino():
    """Wait for Trino to be ready"""
    print("Waiting for Trino to be ready...")
    for i in range(30):
        success, _ = execute_trino_query("SELECT 1", catalog='system', schema='runtime')
        if success:
            print("✓ Trino is ready")
            return True
        time.sleep(2)
    print("✗ Trino is not ready after waiting")
    return False

def main():
    if not wait_for_trino():
        sys.exit(1)
    
    print("\n" + "="*70)
    print("INITIALIZING HIVE TABLES")
    print("="*70)
    
    # Create schema
    print("\n1. Creating procurement schema...")
    success, output = execute_trino_query("CREATE SCHEMA IF NOT EXISTS hive.procurement", catalog='hive', schema='default')
    if success:
        print("✓ Schema created/exists")
    else:
        print(f"✗ Failed to create schema: {output}")
        sys.exit(1)
    
    # Table definitions
    tables = {
        'raw_orders': """
            CREATE TABLE IF NOT EXISTS hive.procurement.raw_orders (
                order_id VARCHAR,
                order_date VARCHAR,
                store_id VARCHAR,
                sku VARCHAR,
                quantity VARCHAR,
                unit_price VARCHAR,
                total_amount VARCHAR,
                timestamp VARCHAR
            )
            WITH (
                format = 'TEXTFILE',
                external_location = 'hdfs://namenode:8020/procurement/raw/orders',
                partitioned_by = ARRAY['batch_date']
            )
        """,
        'raw_stock': """
            CREATE TABLE IF NOT EXISTS hive.procurement.raw_stock (
                warehouse_id VARCHAR,
                sku VARCHAR,
                available_qty VARCHAR,
                reserved_qty VARCHAR,
                snapshot_date VARCHAR,
                timestamp VARCHAR
            )
            WITH (
                format = 'TEXTFILE',
                external_location = 'hdfs://namenode:8020/procurement/raw/stock',
                partitioned_by = ARRAY['batch_date']
            )
        """,
        'aggregated_orders': """
            CREATE TABLE IF NOT EXISTS hive.procurement.aggregated_orders (
                sku VARCHAR,
                total_quantity BIGINT,
                total_revenue DECIMAL(15,2),
                num_orders BIGINT,
                num_stores BIGINT,
                processing_timestamp VARCHAR
            )
            WITH (
                format = 'PARQUET',
                partitioned_by = ARRAY['batch_date']
            )
        """,
        'net_demand': """
            CREATE TABLE IF NOT EXISTS hive.procurement.net_demand (
                sku VARCHAR,
                warehouse_id VARCHAR,
                aggregated_orders BIGINT,
                available_stock INTEGER,
                reserved_stock INTEGER,
                safety_stock INTEGER,
                net_demand_raw INTEGER,
                supplier_id VARCHAR,
                pack_size INTEGER,
                minimum_order_qty INTEGER,
                lead_time_days INTEGER,
                net_demand_rounded INTEGER,
                order_quantity INTEGER,
                processing_timestamp VARCHAR
            )
            WITH (
                format = 'PARQUET',
                partitioned_by = ARRAY['batch_date']
            )
        """,
        'exceptions': """
            CREATE TABLE IF NOT EXISTS hive.procurement.exceptions (
                exception_id VARCHAR,
                exception_type VARCHAR,
                sku VARCHAR,
                store_id VARCHAR,
                warehouse_id VARCHAR,
                exception_detail VARCHAR,
                severity VARCHAR,
                processing_timestamp VARCHAR
            )
            WITH (
                format = 'PARQUET',
                partitioned_by = ARRAY['batch_date']
            )
        """
    }
    
    # Create each table
    for table_name, create_sql in tables.items():
        print(f"\n2. Creating table: {table_name}...")
        success, output = execute_trino_query(create_sql)
        if success:
            print(f"✓ Table {table_name} created/exists")
        else:
            print(f"✗ Failed to create {table_name}: {output}")
            sys.exit(1)
    
    # Verify tables
    print("\n3. Verifying tables...")
    success, output = execute_trino_query("SHOW TABLES")
    if success:
        print("✓ Tables verified:")
        print(output)
    
    print("\n" + "="*70)
    print("✓ TABLE INITIALIZATION COMPLETE")
    print("="*70)

if __name__ == "__main__":
    main()
