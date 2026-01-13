#!/usr/bin/env python3
"""
Pipeline Orchestrator
Coordinates the entire procurement pipeline execution
"""

import os
import sys
import subprocess
from datetime import datetime, timedelta
import time

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.trino_utils import TrinoClient
from utils.hdfs_utils import HDFSClient

class PipelineOrchestrator:
    """Orchestrates the daily procurement pipeline"""
    
    def __init__(self, batch_date):
        self.batch_date = batch_date
        self.trino = TrinoClient()
        self.hdfs = HDFSClient()
        self.start_time = None
        self.errors = []
    
    def log(self, message, level='INFO'):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        prefix = {
            'INFO': '📋',
            'SUCCESS': '✓',
            'ERROR': '✗',
            'WARNING': '⚠'
        }.get(level, '•')
        print(f"[{timestamp}] {prefix} {message}")
    
    def run_python_script(self, script_path, args=None):
        """Run Python script and return success status"""
        args = args or []
        command = ['python3', script_path] + args
        
        try:
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True
            )
            return True, result.stdout
        except subprocess.CalledProcessError as e:
            return False, e.stderr
    
    def step_1_generate_data(self):
        """Step 1: Generate daily orders and stock data"""
        self.log(f"Step 1: Generating daily data for {self.batch_date}")
        
        # Generate orders
        self.log("  Generating orders...")
        success, output = self.run_python_script(
            'scripts/data_generation/generate_orders.py',
            [self.batch_date, '50']  # 50 orders per store
        )
        if not success:
            self.errors.append(f"Order generation failed: {output}")
            return False
        
        # Generate stock
        self.log("  Generating stock snapshot...")
        success, output = self.run_python_script(
            'scripts/data_generation/generate_stock.py',
            [self.batch_date]
        )
        if not success:
            self.errors.append(f"Stock generation failed: {output}")
            return False
        
        self.log("Step 1 complete", 'SUCCESS')
        return True
    
    def step_2_ingest_to_hdfs(self):
        """Step 2: Ingest data to HDFS"""
        self.log(f"Step 2: Ingesting data to HDFS")
        
        success, output = self.run_python_script(
            'scripts/ingestion/ingest_to_hdfs.py',
            [self.batch_date]
        )
        
        if not success:
            self.errors.append(f"HDFS ingestion failed: {output}")
            return False
        
        self.log("Step 2 complete", 'SUCCESS')
        return True
    
    def step_3_repair_partitions(self):
        """Step 3: Repair Hive partitions"""
        self.log("Step 3: Repairing Hive partitions")
        
        tables = ['raw_orders', 'raw_stock']
        
        for table in tables:
            try:
                self.log(f"  Repairing {table}...")
                self.trino.repair_partitions('hive', 'procurement', table)
                self.log(f"  {table} repaired", 'SUCCESS')
            except Exception as e:
                self.errors.append(f"Partition repair failed for {table}: {str(e)}")
                return False
        
        self.log("Step 3 complete", 'SUCCESS')
        return True
    
    def step_4_aggregate_orders(self):
        """Step 4: Aggregate orders by SKU"""
        self.log("Step 4: Aggregating orders by SKU")
        
        # Read SQL from file and substitute batch_date
        with open('sql/trino_aggregation.sql', 'r') as f:
            sql_template = f.read()
        
        # Extract only the INSERT statement
        sql_lines = [line for line in sql_template.split('\n') 
                     if not line.strip().startswith('--') and line.strip()]
        insert_query = '\n'.join(sql_lines)
        insert_query = insert_query.replace('${batch_date}', self.batch_date)
        
        # Execute only the INSERT query
        insert_query = """
        INSERT INTO hive.procurement.aggregated_orders
        SELECT 
            sku,
            SUM(CAST(quantity AS INTEGER)) AS total_quantity,
            SUM(CAST(total_amount AS DECIMAL(15,2))) AS total_revenue,
            COUNT(DISTINCT order_id) AS num_orders,
            COUNT(DISTINCT store_id) AS num_stores,
            CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
            '""" + self.batch_date + """' AS batch_date
        FROM hive.procurement.raw_orders
        WHERE batch_date = '""" + self.batch_date + """'
        GROUP BY sku
        """
        
        try:
            self.trino.execute_query(insert_query.strip())
            self.log("  Orders aggregated successfully", 'SUCCESS')
        except Exception as e:
            self.errors.append(f"Order aggregation failed: {str(e)}")
            return False
        
        self.log("Step 4 complete", 'SUCCESS')
        return True
    
    def step_5_calculate_net_demand(self):
        """Step 5: Calculate net demand"""
        self.log("Step 5: Calculating net demand with supplier rules")
        
        # Simplified net demand query
        query = """
        INSERT INTO hive.procurement.net_demand
        WITH order_aggregates AS (
            SELECT sku, total_quantity AS aggregated_orders
            FROM hive.procurement.aggregated_orders
            WHERE batch_date = '""" + self.batch_date + """'
        ),
        stock_levels AS (
            SELECT warehouse_id, sku, CAST(available_qty AS INTEGER) AS available_qty, CAST(reserved_qty AS INTEGER) AS reserved_qty
            FROM hive.procurement.raw_stock
            WHERE batch_date = '""" + self.batch_date + """'
        ),
        inventory_with_demand AS (
            SELECT 
                s.warehouse_id, s.sku,
                COALESCE(o.aggregated_orders, 0) AS aggregated_orders,
                s.available_qty, s.reserved_qty,
                COALESCE(r.safety_stock_qty, 0) AS safety_stock,
                GREATEST(0, COALESCE(o.aggregated_orders, 0) + COALESCE(r.safety_stock_qty, 0) - (s.available_qty - s.reserved_qty)) AS net_demand_raw
            FROM stock_levels s
            LEFT JOIN order_aggregates o ON s.sku = o.sku
            LEFT JOIN postgresql.master_data.warehouse_inventory_rules r ON s.warehouse_id = r.warehouse_id AND s.sku = r.sku
        ),
        demand_with_suppliers AS (
            SELECT 
                i.warehouse_id, i.sku, i.aggregated_orders,
                i.available_qty, i.reserved_qty, i.safety_stock, i.net_demand_raw,
                sp.supplier_id, sp.pack_size, sp.minimum_order_qty, sp.lead_time_days,
                CASE WHEN i.net_demand_raw > 0 THEN CAST(CEIL(CAST(i.net_demand_raw AS DOUBLE) / sp.pack_size) * sp.pack_size AS INTEGER) ELSE 0 END AS net_demand_rounded
            FROM inventory_with_demand i
            LEFT JOIN postgresql.master_data.supplier_products sp ON i.sku = sp.sku AND sp.is_preferred_supplier = true
            WHERE i.net_demand_raw > 0
        )
        SELECT 
            sku, warehouse_id, aggregated_orders, available_qty, reserved_qty, safety_stock, net_demand_raw,
            supplier_id, pack_size, minimum_order_qty, lead_time_days, net_demand_rounded,
            CASE WHEN net_demand_rounded >= minimum_order_qty THEN net_demand_rounded WHEN net_demand_rounded > 0 THEN minimum_order_qty ELSE 0 END AS order_quantity,
            CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
            '""" + self.batch_date + """' AS batch_date
        FROM demand_with_suppliers
        WHERE supplier_id IS NOT NULL
        """
        
        try:
            self.trino.execute_query(query.strip())
            self.log("  Net demand calculated successfully", 'SUCCESS')
        except Exception as e:
            self.errors.append(f"Net demand calculation failed: {str(e)}")
            return False
        
        self.log("Step 5 complete", 'SUCCESS')
        return True
    
    def step_6_generate_supplier_orders(self):
        """Step 6: Generate supplier order files"""
        self.log("Step 6: Generating supplier order files")
        
        success, output = self.run_python_script(
            'scripts/orchestration/generate_supplier_orders.py',
            [self.batch_date]
        )
        
        if not success:
            self.errors.append(f"Supplier order generation failed: {output}")
            return False
        
        self.log("Step 6 complete", 'SUCCESS')
        return True
    
    def run(self):
        """Execute full pipeline"""
        self.start_time = time.time()
        
        print("\n" + "=" * 70)
        print(f"PROCUREMENT PIPELINE EXECUTION - {self.batch_date}")
        print("=" * 70)
        
        steps = [
            ("Generate Data", self.step_1_generate_data),
            ("Ingest to HDFS", self.step_2_ingest_to_hdfs),
            ("Repair Partitions", self.step_3_repair_partitions),
            ("Aggregate Orders", self.step_4_aggregate_orders),
            ("Calculate Net Demand", self.step_5_calculate_net_demand),
            ("Generate Supplier Orders", self.step_6_generate_supplier_orders)
        ]
        
        for step_name, step_func in steps:
            print(f"\n{'='*70}")
            if not step_func():
                self.log(f"Pipeline failed at: {step_name}", 'ERROR')
                self.print_summary(success=False)
                return False
        
        self.print_summary(success=True)
        return True
    
    def print_summary(self, success):
        """Print execution summary"""
        duration = time.time() - self.start_time
        
        print("\n" + "=" * 70)
        print("PIPELINE EXECUTION SUMMARY")
        print("=" * 70)
        print(f"Batch Date: {self.batch_date}")
        print(f"Status: {'SUCCESS ✓' if success else 'FAILED ✗'}")
        print(f"Duration: {duration:.2f} seconds")
        
        if self.errors:
            print(f"\nErrors ({len(self.errors)}):")
            for error in self.errors:
                print(f"  ✗ {error}")
        
        print("=" * 70)

def main():
    """Main execution"""
    if len(sys.argv) < 2:
        # Default to yesterday
        batch_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        print(f"No date provided, using yesterday: {batch_date}")
    else:
        batch_date = sys.argv[1]
        try:
            datetime.strptime(batch_date, '%Y-%m-%d')
        except ValueError:
            print(f"ERROR: Invalid date format '{batch_date}'. Use YYYY-MM-DD")
            sys.exit(1)
    
    orchestrator = PipelineOrchestrator(batch_date)
    success = orchestrator.run()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()