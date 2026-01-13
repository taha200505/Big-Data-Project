-- ============================================================================
-- Trino SQL: Aggregate Daily Orders by SKU
-- Purpose: Calculate total demand across all stores
-- Input: procurement.raw_orders (partitioned by batch_date)
-- Output: procurement.aggregated_orders (Parquet, partitioned by batch_date)
-- ============================================================================

-- Variables (replace with actual date when executing)
-- SET SESSION batch_date = '2025-12-15';

-- ============================================================================
-- STEP 1: Aggregate orders by SKU
-- ============================================================================
INSERT INTO hive.procurement.aggregated_orders
SELECT 
    sku,
    SUM(quantity) AS total_quantity,
    SUM(total_amount) AS total_revenue,
    COUNT(DISTINCT order_id) AS num_orders,
    COUNT(DISTINCT store_id) AS num_stores,
    CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
    '${batch_date}' AS batch_date
FROM hive.procurement.raw_orders
WHERE batch_date = '${batch_date}'
GROUP BY sku
ORDER BY total_quantity DESC;

-- ============================================================================
-- VERIFICATION: View aggregated results
-- ============================================================================
SELECT 
    sku,
    total_quantity,
    ROUND(total_revenue, 2) AS total_revenue,
    num_orders,
    num_stores,
    batch_date
FROM hive.procurement.aggregated_orders
WHERE batch_date = '${batch_date}'
ORDER BY total_quantity DESC
LIMIT 20;

-- ============================================================================
-- STATISTICS: Summary across all SKUs
-- ============================================================================
SELECT 
    COUNT(DISTINCT sku) AS unique_skus,
    SUM(total_quantity) AS total_units_ordered,
    ROUND(SUM(total_revenue), 2) AS total_revenue_mad,
    SUM(num_orders) AS total_orders,
    batch_date
FROM hive.procurement.aggregated_orders
WHERE batch_date = '${batch_date}'
GROUP BY batch_date;