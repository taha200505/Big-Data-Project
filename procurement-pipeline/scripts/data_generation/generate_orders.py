#!/usr/bin/env python3
"""
Daily Orders Generator for Moroccan Procurement Pipeline
Generates realistic POS order data for specified date
"""

import csv
import os
import sys
from datetime import datetime, timedelta
from faker import Faker
import random
import psycopg2

# Initialize Faker
fake = Faker(['fr_FR'])  # French

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres_admin',
    'user': 'postgres_admin',
    'password': 'supersecure'
}

def get_products_with_prices():
    """Fetch products with prices from PostgreSQL"""
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    query = """
        SELECT sku, product_name, unit_price_mad, category_id
        FROM master_data.products
        ORDER BY sku
    """
    cursor.execute(query)
    products = []
    for row in cursor.fetchall():
        products.append({
            'sku': row[0],
            'name': row[1],
            'price': float(row[2]),
            'category': row[3]
        })
    
    cursor.close()
    conn.close()
    return products

def get_stores():
    """Fetch stores from PostgreSQL"""
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    query = "SELECT store_id, store_name FROM master_data.stores WHERE is_active = TRUE"
    cursor.execute(query)
    stores = [{'id': row[0], 'name': row[1]} for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    return stores

def generate_order_id(date, store_id, order_num):
    """Generate unique order ID"""
    date_str = date.strftime('%Y%m%d')
    return f"ORD-{date_str}-{store_id}-{order_num:05d}"

def generate_orders_for_date(target_date, num_orders_per_store=50):
    """
    Generate orders for a specific date
    
    Args:
        target_date: datetime object for the target date
        num_orders_per_store: Number of orders per store (default: 50)
    
    Returns:
        List of order dictionaries
    """
    products = get_products_with_prices()
    stores = get_stores()
    
    if not products or not stores:
        print("ERROR: No products or stores found in database")
        return []
    
    orders = []
    
    print(f"Generating orders for {target_date.strftime('%Y-%m-%d')}...")
    print(f"  Stores: {len(stores)}")
    print(f"  Products: {len(products)}")
    print(f"  Orders per store: {num_orders_per_store}")
    
    for store in stores:
        for order_num in range(1, num_orders_per_store + 1):
            # Generate order
            order_id = generate_order_id(target_date, store['id'], order_num)
            
            # Random number of items per order (1-10)
            num_items = random.randint(1, 10)
            
            # Select random products (weighted by category popularity)
            selected_products = random.sample(products, min(num_items, len(products)))
            
            for product in selected_products:
                # Quantity based on product type (fresh items: 1-5, packaged: 1-20)
                if product['category'] == 'CAT008':  # Fresh produce
                    quantity = random.randint(1, 5)
                else:
                    quantity = random.randint(1, 20)
                
                # Calculate total
                total_amount = round(quantity * product['price'], 2)
                
                # Generate timestamp within business hours (8:00 - 22:00)
                hour = random.randint(8, 21)
                minute = random.randint(0, 59)
                second = random.randint(0, 59)
                timestamp = target_date.replace(hour=hour, minute=minute, second=second)
                
                order = {
                    'order_id': order_id,
                    'order_date': target_date.strftime('%Y-%m-%d'),
                    'store_id': store['id'],
                    'sku': product['sku'],
                    'quantity': quantity,
                    'unit_price': product['price'],
                    'total_amount': total_amount,
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S')
                }
                orders.append(order)
    
    print(f"  Generated {len(orders)} order line items")
    return orders

def save_orders_to_csv(orders, output_dir, batch_date):
    """
    Save orders to CSV file
    
    Args:
        orders: List of order dictionaries
        output_dir: Output directory path
        batch_date: Date string for folder organization (YYYY-MM-DD)
    """
    # Create directory structure: data/raw/orders/YYYY-MM-DD/
    date_dir = os.path.join(output_dir, batch_date)
    os.makedirs(date_dir, exist_ok=True)
    
    filename = os.path.join(date_dir, f'orders_{batch_date}.csv')
    
    fieldnames = ['order_id', 'order_date', 'store_id', 'sku', 'quantity', 
                  'unit_price', 'total_amount', 'timestamp']
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(orders)
    
    print(f"✓ Orders saved to: {filename}")
    print(f"  File size: {os.path.getsize(filename):,} bytes")
    return filename

def main():
    """Main execution"""
    # Configuration
    OUTPUT_DIR = 'data/raw/orders'
    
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
    
    # Number of orders per store (can be overridden)
    num_orders = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    
    print("=" * 60)
    print("DAILY ORDERS GENERATOR")
    print("=" * 60)
    print(f"Target Date: {target_date.strftime('%Y-%m-%d')}")
    print(f"Orders per store: {num_orders}")
    print("=" * 60)
    
    # Generate orders
    orders = generate_orders_for_date(target_date, num_orders)
    
    if not orders:
        print("ERROR: No orders generated")
        sys.exit(1)
    
    # Save to CSV
    batch_date = target_date.strftime('%Y-%m-%d')
    save_orders_to_csv(orders, OUTPUT_DIR, batch_date)
    
    print("=" * 60)
    print("✓ Order generation complete")
    print("=" * 60)

if __name__ == "__main__":
    main()