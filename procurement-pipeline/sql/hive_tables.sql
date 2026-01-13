-- ============================================================================
-- Hive External Tables for HDFS Data Lake
-- Purpose: Schema registry for Trino to query HDFS files
-- ============================================================================

-- Create database for procurement pipeline
CREATE DATABASE IF NOT EXISTS procurement;
USE procurement;

-- ============================================================================
-- 1. RAW ORDERS (Daily customer orders from POS)
-- ============================================================================
CREATE EXTERNAL TABLE IF NOT EXISTS procurement.raw_orders (
    order_id STRING,
    order_date STRING,
    store_id STRING,
    sku STRING,
    quantity INT,
    unit_price DECIMAL(10,2),
    total_amount DECIMAL(10,2),
    timestamp STRING
)
PARTITIONED BY (batch_date STRING)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:8020/procurement/raw/orders'
TBLPROPERTIES (
    'skip.header.line.count'='1',
    'serialization.null.format'=''
);

-- ============================================================================
-- 2. RAW STOCK (Daily warehouse inventory snapshots)
-- ============================================================================
CREATE EXTERNAL TABLE IF NOT EXISTS procurement.raw_stock (
    warehouse_id STRING,
    sku STRING,
    available_qty INT,
    reserved_qty INT,
    snapshot_date STRING,
    timestamp STRING
)
PARTITIONED BY (batch_date STRING)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:8020/procurement/raw/stock'
TBLPROPERTIES (
    'skip.header.line.count'='1',
    'serialization.null.format'=''
);

-- ============================================================================
-- 3. PROCESSED: AGGREGATED ORDERS (Daily demand per SKU)
-- ============================================================================
CREATE EXTERNAL TABLE IF NOT EXISTS procurement.aggregated_orders (
    sku STRING,
    total_quantity BIGINT,
    total_revenue DECIMAL(15,2),
    num_orders BIGINT,
    num_stores BIGINT,
    processing_timestamp STRING
)
PARTITIONED BY (batch_date STRING)
STORED AS PARQUET
LOCATION 'hdfs://namenode:8020/procurement/processed/aggregated_orders'
TBLPROPERTIES (
    'parquet.compression'='SNAPPY'
);

-- ============================================================================
-- 4. PROCESSED: NET DEMAND (Replenishment requirements)
-- ============================================================================
CREATE EXTERNAL TABLE IF NOT EXISTS procurement.net_demand (
    sku STRING,
    warehouse_id STRING,
    aggregated_orders BIGINT,
    available_stock INT,
    reserved_stock INT,
    safety_stock INT,
    net_demand_raw INT,
    supplier_id STRING,
    pack_size INT,
    minimum_order_qty INT,
    lead_time_days INT,
    net_demand_rounded INT,
    order_quantity INT,
    processing_timestamp STRING
)
PARTITIONED BY (batch_date STRING)
STORED AS PARQUET
LOCATION 'hdfs://namenode:8020/procurement/processed/net_demand'
TBLPROPERTIES (
    'parquet.compression'='SNAPPY'
);

-- ============================================================================
-- 5. EXCEPTIONS LOG
-- ============================================================================
CREATE EXTERNAL TABLE IF NOT EXISTS procurement.exceptions (
    exception_id STRING,
    exception_type STRING,
    sku STRING,
    store_id STRING,
    warehouse_id STRING,
    exception_detail STRING,
    severity STRING,
    processing_timestamp STRING
)
PARTITIONED BY (batch_date STRING)
STORED AS PARQUET
LOCATION 'hdfs://namenode:8020/procurement/logs/exceptions'
TBLPROPERTIES (
    'parquet.compression'='SNAPPY'
);

-- ============================================================================
-- REPAIR PARTITIONS (to be run after data ingestion)
-- ============================================================================
-- These commands should be run after uploading data for new dates
-- Example: MSCK REPAIR TABLE procurement.raw_orders;

SHOW TABLES IN procurement;