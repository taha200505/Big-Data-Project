-- ============================================================================
-- Trino SQL: Calculate Net Demand and Apply Supplier Rules
-- Purpose: Determine replenishment quantities per warehouse and SKU
-- Joins: HDFS data + PostgreSQL master data
-- Business Logic: net_demand = max(0, orders + safety_stock - (available - reserved))
-- ============================================================================

-- Variables (replace with actual date)
-- SET SESSION batch_date = '2025-12-15';

-- ============================================================================
-- STEP 1: Calculate Net Demand with Supplier Rules
-- ============================================================================
INSERT INTO hive.procurement.net_demand
WITH order_aggregates AS (
    -- Get aggregated orders per SKU
    SELECT 
        sku,
        total_quantity AS aggregated_orders
    FROM hive.procurement.aggregated_orders
    WHERE batch_date = '${batch_date}'
),
stock_levels AS (
    -- Get latest stock levels per warehouse and SKU
    SELECT 
        warehouse_id,
        sku,
        available_qty,
        reserved_qty
    FROM hive.procurement.raw_stock
    WHERE batch_date = '${batch_date}'
),
inventory_with_demand AS (
    -- Join stock with orders and calculate preliminary net demand
    SELECT 
        s.warehouse_id,
        s.sku,
        COALESCE(o.aggregated_orders, 0) AS aggregated_orders,
        s.available_qty,
        s.reserved_qty,
        COALESCE(r.safety_stock_qty, 0) AS safety_stock,
        -- Net demand formula
        GREATEST(
            0,
            COALESCE(o.aggregated_orders, 0) + 
            COALESCE(r.safety_stock_qty, 0) - 
            (s.available_qty - s.reserved_qty)
        ) AS net_demand_raw
    FROM stock_levels s
    LEFT JOIN order_aggregates o ON s.sku = o.sku
    LEFT JOIN postgresql.master_data.warehouse_inventory_rules r 
        ON s.warehouse_id = r.warehouse_id AND s.sku = r.sku
),
demand_with_suppliers AS (
    -- Join with supplier catalog to get constraints
    SELECT 
        i.warehouse_id,
        i.sku,
        i.aggregated_orders,
        i.available_qty,
        i.reserved_qty,
        i.safety_stock,
        i.net_demand_raw,
        sp.supplier_id,
        sp.pack_size,
        sp.minimum_order_qty,
        sp.lead_time_days,
        -- Round up to nearest pack size
        CASE 
            WHEN i.net_demand_raw > 0 THEN
                CAST(CEIL(CAST(i.net_demand_raw AS DOUBLE) / sp.pack_size) * sp.pack_size AS INTEGER)
            ELSE 0
        END AS net_demand_rounded
    FROM inventory_with_demand i
    LEFT JOIN postgresql.master_data.supplier_products sp 
        ON i.sku = sp.sku AND sp.is_preferred_supplier = true
    WHERE i.net_demand_raw > 0  -- Only include items that need replenishment
)
SELECT 
    sku,
    warehouse_id,
    aggregated_orders,
    available_qty,
    reserved_qty,
    safety_stock,
    net_demand_raw,
    supplier_id,
    pack_size,
    minimum_order_qty,
    lead_time_days,
    net_demand_rounded,
    -- Apply MOQ constraint
    CASE 
        WHEN net_demand_rounded >= minimum_order_qty THEN net_demand_rounded
        WHEN net_demand_rounded > 0 THEN minimum_order_qty
        ELSE 0
    END AS order_quantity,
    CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
    '${batch_date}' AS batch_date
FROM demand_with_suppliers
WHERE supplier_id IS NOT NULL  -- Only include SKUs with mapped suppliers
ORDER BY warehouse_id, sku;

-- ============================================================================
-- VERIFICATION: View net demand results
-- ============================================================================
SELECT 
    warehouse_id,
    sku,
    aggregated_orders,
    available_qty - reserved_qty AS net_available,
    safety_stock,
    net_demand_raw,
    supplier_id,
    pack_size,
    minimum_order_qty,
    order_quantity,
    batch_date
FROM hive.procurement.net_demand
WHERE batch_date = '${batch_date}'
ORDER BY order_quantity DESC
LIMIT 20;

-- ============================================================================
-- STATISTICS: Replenishment Summary
-- ============================================================================
SELECT 
    COUNT(DISTINCT sku) AS skus_requiring_replenishment,
    COUNT(DISTINCT supplier_id) AS suppliers_involved,
    SUM(order_quantity) AS total_units_to_order,
    SUM(order_quantity * pack_size) AS total_packs_to_order,
    batch_date
FROM hive.procurement.net_demand
WHERE batch_date = '${batch_date}'
  AND order_quantity > 0
GROUP BY batch_date;

-- ============================================================================
-- BY SUPPLIER: Replenishment breakdown
-- ============================================================================
SELECT 
    supplier_id,
    s.supplier_name,
    COUNT(DISTINCT nd.sku) AS num_skus,
    SUM(nd.order_quantity) AS total_units,
    nd.batch_date
FROM hive.procurement.net_demand nd
JOIN postgresql.master_data.suppliers s ON nd.supplier_id = s.supplier_id
WHERE nd.batch_date = '${batch_date}'
  AND nd.order_quantity > 0
GROUP BY supplier_id, s.supplier_name, nd.batch_date
ORDER BY total_units DESC;