#!/usr/bin/env python3
"""
Data Ingestion Script - Upload daily data to HDFS
Handles orders and stock snapshots
"""

import os
import sys
from datetime import datetime
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.hdfs_utils import HDFSClient, copy_to_namenode_container

def validate_csv_file(filepath):
    """Basic validation of CSV file"""
    if not os.path.exists(filepath):
        return False, f"File not found: {filepath}"
    
    if os.path.getsize(filepath) == 0:
        return False, f"File is empty: {filepath}"
    
    # Check if file is readable
    try:
        with open(filepath, 'r') as f:
            header = f.readline()
            if not header:
                return False, f"File has no header: {filepath}"
    except Exception as e:
        return False, f"Cannot read file: {e}"
    
    return True, "Valid"

def ingest_orders(batch_date, local_dir='data/raw/orders'):
    """
    Ingest orders for a specific batch date to HDFS
    
    Args:
        batch_date: Date string (YYYY-MM-DD)
        local_dir: Local directory containing orders
    """
    client = HDFSClient()
    
    # Construct paths
    local_file = os.path.join(local_dir, batch_date, f'orders_{batch_date}.csv')
    hdfs_dir = f'/procurement/raw/orders/batch_date={batch_date}'
    hdfs_file = f'{hdfs_dir}/orders_{batch_date}.csv'
    
    print(f"\n📤 Ingesting Orders for {batch_date}")
    print(f"  Local: {local_file}")
    print(f"  HDFS:  {hdfs_file}")
    
    # Validate file
    valid, message = validate_csv_file(local_file)
    if not valid:
        print(f"  ✗ Validation failed: {message}")
        return False
    
    file_size = os.path.getsize(local_file)
    print(f"  File size: {file_size:,} bytes")
    
    # Create HDFS directory
    try:
        client.mkdir(hdfs_dir, parents=True)
        print(f"  ✓ Created HDFS directory: {hdfs_dir}")
    except Exception as e:
        print(f"  ⚠ Directory may already exist: {e}")
    
    # Copy file to container first
    try:
        container_path = copy_to_namenode_container(local_file, '/tmp')
        print(f"  ✓ Copied to container: {container_path}")
    except Exception as e:
        print(f"  ✗ Failed to copy to container: {e}")
        return False
    
    # Upload to HDFS
    try:
        client.put(container_path, hdfs_file, force=True)
        print(f"  ✓ Uploaded to HDFS: {hdfs_file}")
        
        # Verify upload
        if client.test_exists(hdfs_file):
            hdfs_size = client.get_file_size(hdfs_file)
            print(f"  ✓ Verified in HDFS ({hdfs_size:,} bytes)")
            return True
        else:
            print(f"  ✗ File not found in HDFS after upload")
            return False
    except Exception as e:
        print(f"  ✗ Upload failed: {e}")
        return False

def ingest_stock(batch_date, local_dir='data/raw/stock'):
    """
    Ingest stock snapshot for a specific batch date to HDFS
    
    Args:
        batch_date: Date string (YYYY-MM-DD)
        local_dir: Local directory containing stock snapshots
    """
    client = HDFSClient()
    
    # Construct paths
    local_file = os.path.join(local_dir, batch_date, f'stock_{batch_date}.csv')
    hdfs_dir = f'/procurement/raw/stock/batch_date={batch_date}'
    hdfs_file = f'{hdfs_dir}/stock_{batch_date}.csv'
    
    print(f"\n📤 Ingesting Stock Snapshot for {batch_date}")
    print(f"  Local: {local_file}")
    print(f"  HDFS:  {hdfs_file}")
    
    # Validate file
    valid, message = validate_csv_file(local_file)
    if not valid:
        print(f"  ✗ Validation failed: {message}")
        return False
    
    file_size = os.path.getsize(local_file)
    print(f"  File size: {file_size:,} bytes")
    
    # Create HDFS directory
    try:
        client.mkdir(hdfs_dir, parents=True)
        print(f"  ✓ Created HDFS directory: {hdfs_dir}")
    except Exception as e:
        print(f"  ⚠ Directory may already exist: {e}")
    
    # Copy file to container first
    try:
        container_path = copy_to_namenode_container(local_file, '/tmp')
        print(f"  ✓ Copied to container: {container_path}")
    except Exception as e:
        print(f"  ✗ Failed to copy to container: {e}")
        return False
    
    # Upload to HDFS
    try:
        client.put(container_path, hdfs_file, force=True)
        print(f"  ✓ Uploaded to HDFS: {hdfs_file}")
        
        # Verify upload
        if client.test_exists(hdfs_file):
            hdfs_size = client.get_file_size(hdfs_file)
            print(f"  ✓ Verified in HDFS ({hdfs_size:,} bytes)")
            return True
        else:
            print(f"  ✗ File not found in HDFS after upload")
            return False
    except Exception as e:
        print(f"  ✗ Upload failed: {e}")
        return False

def main():
    """Main ingestion workflow"""
    if len(sys.argv) < 2:
        print("Usage: python ingest_to_hdfs.py YYYY-MM-DD")
        sys.exit(1)
    
    batch_date = sys.argv[1]
    
    # Validate date format
    try:
        datetime.strptime(batch_date, '%Y-%m-%d')
    except ValueError:
        print(f"ERROR: Invalid date format '{batch_date}'. Use YYYY-MM-DD")
        sys.exit(1)
    
    print("=" * 60)
    print("DATA INGESTION TO HDFS")
    print("=" * 60)
    print(f"Batch Date: {batch_date}")
    print("=" * 60)
    
    # Ingest orders
    orders_success = ingest_orders(batch_date)
    
    # Ingest stock
    stock_success = ingest_stock(batch_date)
    
    print("\n" + "=" * 60)
    print("INGESTION SUMMARY")
    print("=" * 60)
    print(f"Orders:  {'✓ Success' if orders_success else '✗ Failed'}")
    print(f"Stock:   {'✓ Success' if stock_success else '✗ Failed'}")
    print("=" * 60)
    
    if orders_success and stock_success:
        print("\n✓ All data ingested successfully")
        
        # Remind user to repair Hive partitions
        print("\n📋 Next steps:")
        print("1. Connect to Trino:")
        print("   docker exec -it trino trino")
        print("2. Repair Hive partitions:")
        print("   CALL system.sync_partition_metadata('procurement', 'raw_orders', 'ADD');")
        print("   CALL system.sync_partition_metadata('procurement', 'raw_stock', 'ADD');")
        return 0
    else:
        print("\n✗ Ingestion failed for some files")
        return 1

if __name__ == "__main__":
    sys.exit(main())