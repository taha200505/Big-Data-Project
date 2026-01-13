#!/usr/bin/env python3
"""
Daily Stock Snapshot Generator for Moroccan Procurement Pipeline
Generates warehouse inventory snapshots for specified date
"""

import csv
import os
import sys
from datetime import datetime, timedelta
import random
import psycopg2

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres_admin',
    'user': 'postgres_admin',
    'password': 'supersecure'
}

def get_warehouse_inventory_rules():
    """Fetch warehouse inventory rules from PostgreSQL"""
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    query = """
        SELECT 
            wir.warehouse_id,
            wir.sku,
            wir.safety_stock_qty,
            wir.max_stock_qty,
            wir.reorder_point,
            w.warehouse_name,
            p.product_name
        FROM master_data.warehouse_inventory_rules wir
        JOIN master_data.warehouses w ON wir.warehouse_id = w.warehouse_id
        JOIN master_data.products p ON wir.sku = p.sku
        WHERE w.is_active = TRUE
        ORDER BY wir.warehouse_id, wir.sku
    """
    cursor.execute(query)
    rules = []
    for row in cursor.fetchall():
        rules.append({
            'warehouse_id': row[0],
            'sku': row[1],
            'safety_stock': row[2],
            'max_stock': row[3],
            'reorder_point': row[4],
            'warehouse_name': row[5],
            'product_name': row[6]
        })
    
    cursor.close()
    conn.close()
    return rules

def generate_stock_snapshot(target_date, variance_pct=0.3):
    """
    Generate stock snapshot for a specific date
    
    Args:
        target_date: datetime object for the target date
        variance_pct: Variance percentage for realistic stock levels (default: 30%)
    
    Returns:
        List of stock snapshot dictionaries
    """
    rules = get_warehouse_inventory_rules()
    
    if not rules:
        print("ERROR: No warehouse inventory rules found in database")
        return []
    
    snapshots = []
    
    print(f"Generating stock snapshot for {target_date.strftime('%Y-%m-%d')}...")
    print(f"  Warehouse-SKU combinations: {len(rules)}")
    
    for rule in rules:
        # Generate realistic stock levels based on safety stock and max stock
        safety_stock = rule['safety_stock']
        max_stock = rule['max_stock']
        reorder_point = rule['reorder_point']
        
        # Most items should be between reorder point and max stock
        # Occasionally below reorder point (to trigger replenishment)
        if random.random() < 0.15:  # 15% chance below reorder point
            available_qty = random.randint(0, reorder_point)
        else:
            # Normal stock level between reorder point and max
            available_qty = random.randint(reorder_point, max_stock)
        
        # Add variance
        variance = int(available_qty * variance_pct * random.uniform(-1, 1))
        available_qty = max(0, available_qty + variance)
        
        # Reserved quantity (items allocated to orders but not yet picked)
        # Typically 5-15% of available stock
        reserved_pct = random.uniform(0.05, 0.15)
        reserved_qty = int(available_qty * reserved_pct)
        
        # Ensure reserved doesn't exceed available
        reserved_qty = min(reserved_qty, max(0, available_qty - safety_stock))
        
        # Generate timestamp (end of day snapshot)
        timestamp = target_date.replace(hour=22, minute=0, second=0)
        
        snapshot = {
            'warehouse_id': rule['warehouse_id'],
            'sku': rule['sku'],
            'available_qty': available_qty,
            'reserved_qty': reserved_qty,
            'snapshot_date': target_date.strftime('%Y-%m-%d'),
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }
        snapshots.append(snapshot)
    
    print(f"  Generated {len(snapshots)} stock records")
    return snapshots

def save_stock_to_csv(snapshots, output_dir, batch_date):
    """
    Save stock snapshots to CSV file
    
    Args:
        snapshots: List of snapshot dictionaries
        output_dir: Output directory path
        batch_date: Date string for folder organization (YYYY-MM-DD)
    """
    # Create directory structure: data/raw/stock/YYYY-MM-DD/
    date_dir = os.path.join(output_dir, batch_date)
    os.makedirs(date_dir, exist_ok=True)
    
    filename = os.path.join(date_dir, f'stock_{batch_date}.csv')
    
    fieldnames = ['warehouse_id', 'sku', 'available_qty', 'reserved_qty', 
                  'snapshot_date', 'timestamp']
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(snapshots)
    
    print(f"✓ Stock snapshot saved to: {filename}")
    print(f"  File size: {os.path.getsize(filename):,} bytes")
    return filename

def main():
    """Main execution"""
    # Configuration
    OUTPUT_DIR = 'data/raw/stock'
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        target_date_str = sys.argv[1]
        try:
            target_date = datetime.strptime(target_date_str, '%Y-%m-%d')
        except ValueError:
            print(f"ERROR: Invalid date format. Use YYYY-MM-DD")
            sys.exit(1)
    else:
        # Default: yesterday's date
        target_date = datetime.now() - timedelta(days=1)
    
    print("=" * 60)
    print("DAILY STOCK SNAPSHOT GENERATOR")
    print("=" * 60)
    print(f"Target Date: {target_date.strftime('%Y-%m-%d')}")
    print("=" * 60)
    
    # Generate stock snapshot
    snapshots = generate_stock_snapshot(target_date)
    
    if not snapshots:
        print("ERROR: No stock snapshots generated")
        sys.exit(1)
    
    # Save to CSV
    batch_date = target_date.strftime('%Y-%m-%d')
    save_stock_to_csv(snapshots, OUTPUT_DIR, batch_date)
    
    # Print summary statistics
    print("\n📊 Summary Statistics:")
    total_available = sum(s['available_qty'] for s in snapshots)
    total_reserved = sum(s['reserved_qty'] for s in snapshots)
    print(f"  Total Available Stock: {total_available:,} units")
    print(f"  Total Reserved Stock: {total_reserved:,} units")
    print(f"  Net Available: {total_available - total_reserved:,} units")
    
    print("=" * 60)
    print("✓ Stock snapshot generation complete")
    print("=" * 60)

if __name__ == "__main__":
    main()