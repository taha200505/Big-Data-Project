#!/usr/bin/env python3
"""
Supplier Order Generation Script
Reads net demand from Trino and generates JSON order files per supplier
"""

import json
import os
import sys
from datetime import datetime
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.trino_utils import TrinoClient

def generate_supplier_orders(batch_date, output_dir='data/output/supplier_orders'):
    """
    Generate supplier order files for a specific batch date
    
    Args:
        batch_date: Date string (YYYY-MM-DD)
        output_dir: Output directory for JSON files
    """
    client = TrinoClient()
    
    print(f"\n📋 Generating Supplier Orders for {batch_date}")
    print("=" * 60)
    
    # Query net demand grouped by supplier
    query = f"""
        SELECT 
            nd.supplier_id,
            s.supplier_name,
            s.supplier_city,
            s.contact_email,
            nd.warehouse_id,
            nd.sku,
            p.product_name,
            nd.order_quantity,
            nd.pack_size,
            nd.lead_time_days,
            sp.cost_price_mad,
            nd.order_quantity * sp.cost_price_mad AS line_total_mad
        FROM hive.procurement.net_demand nd
        JOIN postgresql.master_data.suppliers s 
            ON nd.supplier_id = s.supplier_id
        JOIN postgresql.master_data.products p 
            ON nd.sku = p.sku
        JOIN postgresql.master_data.supplier_products sp 
            ON nd.supplier_id = sp.supplier_id AND nd.sku = sp.sku
        WHERE nd.batch_date = '{batch_date}'
          AND nd.order_quantity > 0
        ORDER BY nd.supplier_id, nd.warehouse_id, nd.sku
    """
    
    print(f"Executing query...")
    results = client.execute_query(query)
    
    if not results:
        print("⚠ No replenishment orders required for this date")
        return []
    
    print(f"✓ Found {len(results)} order lines")
    
    # Group by supplier
    suppliers_data = {}
    for row in results:
        supplier_id = row['supplier_id']
        
        if supplier_id not in suppliers_data:
            suppliers_data[supplier_id] = {
                'supplier_id': supplier_id,
                'supplier_name': row['supplier_name'],
                'supplier_city': row['supplier_city'],
                'contact_email': row['contact_email'],
                'order_lines': []
            }
        
        # Add order line
        order_line = {
            'warehouse_id': row['warehouse_id'],
            'sku': row['sku'],
            'product_name': row['product_name'],
            'order_quantity': row['order_quantity'],
            'pack_size': row['pack_size'],
            'lead_time_days': row['lead_time_days'],
            'unit_cost_mad': float(row['cost_price_mad']),
            'line_total_mad': float(row['line_total_mad'])
        }
        suppliers_data[supplier_id]['order_lines'].append(order_line)
    
    print(f"✓ Grouped into {len(suppliers_data)} supplier orders")
    
    # Generate JSON files
    date_dir = os.path.join(output_dir, batch_date)
    os.makedirs(date_dir, exist_ok=True)
    
    generated_files = []
    
    for supplier_id, supplier_data in suppliers_data.items():
        # Calculate order totals
        total_lines = len(supplier_data['order_lines'])
        total_amount = sum(line['line_total_mad'] for line in supplier_data['order_lines'])
        
        # Create order document
        order_doc = {
            'order_header': {
                'order_id': f"PO-{batch_date}-{supplier_id}",
                'order_date': batch_date,
                'delivery_date_requested': calculate_delivery_date(
                    batch_date,
                    max(line['lead_time_days'] for line in supplier_data['order_lines'])
                ),
                'order_type': 'REPLENISHMENT',
                'currency': 'MAD'
            },
            'supplier': {
                'supplier_id': supplier_data['supplier_id'],
                'supplier_name': supplier_data['supplier_name'],
                'supplier_city': supplier_data['supplier_city'],
                'contact_email': supplier_data['contact_email']
            },
            'order_summary': {
                'total_lines': total_lines,
                'total_units': sum(line['order_quantity'] for line in supplier_data['order_lines']),
                'total_amount_mad': round(total_amount, 2)
            },
            'order_lines': supplier_data['order_lines'],
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'generated_by': 'procurement_pipeline',
                'batch_date': batch_date
            }
        }
        
        # Save to JSON file
        filename = os.path.join(date_dir, f'order_{supplier_id}_{batch_date}.json')
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(order_doc, f, indent=2, ensure_ascii=False)
        
        generated_files.append(filename)
        
        print(f"\n✓ Generated: {filename}")
        print(f"  Supplier: {supplier_data['supplier_name']}")
        print(f"  Lines: {total_lines}")
        print(f"  Total: {total_amount:,.2f} MAD")
    
    return generated_files

def calculate_delivery_date(order_date_str, lead_time_days):
    """Calculate expected delivery date"""
    from datetime import timedelta
    order_date = datetime.strptime(order_date_str, '%Y-%m-%d')
    delivery_date = order_date + timedelta(days=lead_time_days)
    return delivery_date.strftime('%Y-%m-%d')

def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("Usage: python generate_supplier_orders.py YYYY-MM-DD")
        sys.exit(1)
    
    batch_date = sys.argv[1]
    
    # Validate date format
    try:
        datetime.strptime(batch_date, '%Y-%m-%d')
    except ValueError:
        print(f"ERROR: Invalid date format '{batch_date}'. Use YYYY-MM-DD")
        sys.exit(1)
    
    print("=" * 60)
    print("SUPPLIER ORDER GENERATION")
    print("=" * 60)
    
    files = generate_supplier_orders(batch_date)
    
    print("\n" + "=" * 60)
    print("GENERATION SUMMARY")
    print("=" * 60)
    print(f"Batch Date: {batch_date}")
    print(f"Orders Generated: {len(files)}")
    print("=" * 60)
    
    if files:
        print("\n✓ Supplier orders generated successfully")
        print("\n📁 Output files:")
        for f in files:
            print(f"  - {f}")
    else:
        print("\n⚠ No orders generated (no replenishment needed)")

if __name__ == "__main__":
    main()