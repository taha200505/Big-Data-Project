#!/usr/bin/env python3
"""
Trino Utilities for Procurement Pipeline
Python client for executing Trino queries
"""

import subprocess
import json
import csv
from io import StringIO

class TrinoClient:
    """Simple Trino client using docker exec and trino CLI"""
    
    def __init__(self, container_name='trino', host='localhost', port=8080, user='trino'):
        self.container_name = container_name
        self.host = host
        self.port = port
        self.user = user
    
    def execute_query(self, query, catalog='hive', schema='procurement'):
        """
        Execute Trino query and return results as list of dictionaries
        
        Args:
            query: SQL query string
            catalog: Trino catalog (default: hive)
            schema: Schema name (default: procurement)
        
        Returns:
            List of dictionaries (one per row)
        """
        # Prepare command
        trino_cmd = f"trino --catalog {catalog} --schema {schema} --output-format JSON --execute \"{query}\""
        full_command = f"docker exec {self.container_name} {trino_cmd}"
        
        try:
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse JSON output (one JSON object per line)
            results = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        results.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            
            return results
        except subprocess.CalledProcessError as e:
            print(f"ERROR executing Trino query: {e.stderr}")
            raise
    
    def execute_query_to_csv(self, query, output_file, catalog='hive', schema='procurement'):
        """
        Execute Trino query and save results to CSV
        
        Args:
            query: SQL query string
            output_file: Path to output CSV file
            catalog: Trino catalog
            schema: Schema name
        """
        trino_cmd = f"trino --catalog {catalog} --schema {schema} --output-format CSV --execute \"{query}\""
        full_command = f"docker exec {self.container_name} {trino_cmd}"
        
        try:
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Write to file
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(result.stdout)
            
            print(f"✓ Query results saved to: {output_file}")
        except subprocess.CalledProcessError as e:
            print(f"ERROR executing Trino query: {e.stderr}")
            raise
    
    def test_connection(self):
        """Test Trino connection"""
        try:
            result = self.execute_query("SELECT 1 AS test")
            return len(result) > 0
        except:
            return False
    
    def show_catalogs(self):
        """List available catalogs"""
        return self.execute_query("SHOW CATALOGS", catalog='system', schema='metadata')
    
    def show_schemas(self, catalog='hive'):
        """List schemas in catalog"""
        return self.execute_query(f"SHOW SCHEMAS FROM {catalog}", catalog='system', schema='metadata')
    
    def show_tables(self, catalog='hive', schema='procurement'):
        """List tables in schema"""
        return self.execute_query(f"SHOW TABLES FROM {catalog}.{schema}", catalog=catalog, schema=schema)
    
    def repair_partitions(self, catalog, schema, table):
        """Repair table partitions (sync with HDFS) - Trino version"""
        # Trino uses system.sync_partition_metadata instead of MSCK REPAIR TABLE
        query = f"CALL system.sync_partition_metadata('{schema}', '{table}', 'ADD')"
        return self.execute_query(query, catalog=catalog, schema=schema)

if __name__ == "__main__":
    # Test Trino connection
    print("=" * 60)
    print("TRINO UTILITIES TEST")
    print("=" * 60)
    
    client = TrinoClient()
    
    # Test connection
    print("\n1. Testing connection...")
    if client.test_connection():
        print("✓ Trino connection successful")
    else:
        print("✗ Trino connection failed")
        exit(1)
    
    # Show catalogs
    print("\n2. Available catalogs:")
    catalogs = client.show_catalogs()
    for cat in catalogs:
        print(f"  - {cat.get('Catalog', 'unknown')}")
    
    # Show schemas in hive
    print("\n3. Schemas in 'hive' catalog:")
    try:
        schemas = client.show_schemas('hive')
        for sch in schemas:
            print(f"  - {sch.get('Schema', 'unknown')}")
    except Exception as e:
        print(f"  ⚠ Could not list schemas: {e}")
    
    # Show tables in procurement schema
    print("\n4. Tables in 'procurement' schema:")
    try:
        tables = client.show_tables('hive', 'procurement')
        for tbl in tables:
            print(f"  - {tbl.get('Table', 'unknown')}")
    except Exception as e:
        print(f"  ⚠ Could not list tables: {e}")
    
    print("\n" + "=" * 60)
    print("✓ Trino utilities test complete")
    print("=" * 60)