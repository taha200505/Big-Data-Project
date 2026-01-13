#!/bin/bash
# ===========================================================================
# Procurement Pipeline Execution Script
# Simplified orchestration using bash
# ===========================================================================

set -e  # Exit on error

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BATCH_DATE="${1:-$(date -d yesterday +%Y-%m-%d)}"
LOG_DIR="${PROJECT_ROOT}/logs"
LOG_FILE="${LOG_DIR}/pipeline_${BATCH_DATE}.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    local level=$1
    shift
    local message="$@"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    case $level in
        INFO)
            echo -e "${BLUE}[${timestamp}] ℹ ${message}${NC}" | tee -a "$LOG_FILE"
            ;;
        SUCCESS)
            echo -e "${GREEN}[${timestamp}] ✓ ${message}${NC}" | tee -a "$LOG_FILE"
            ;;
        ERROR)
            echo -e "${RED}[${timestamp}] ✗ ${message}${NC}" | tee -a "$LOG_FILE"
            ;;
        WARNING)
            echo -e "${YELLOW}[${timestamp}] ⚠ ${message}${NC}" | tee -a "$LOG_FILE"
            ;;
    esac
}

# Create log directory
mkdir -p "$LOG_DIR"

# Banner
echo "======================================================================" | tee -a "$LOG_FILE"
echo "PROCUREMENT PIPELINE EXECUTION" | tee -a "$LOG_FILE"
echo "======================================================================" | tee -a "$LOG_FILE"
echo "Batch Date: $BATCH_DATE" | tee -a "$LOG_FILE"
echo "Start Time: $(date '+%Y-%m-%d %H:%M:%S')" | tee -a "$LOG_FILE"
echo "======================================================================" | tee -a "$LOG_FILE"

START_TIME=$(date +%s)

# ===========================================================================
# STEP 1: Generate Daily Data
# ===========================================================================
log INFO "Step 1: Generating daily data..."
cd "$PROJECT_ROOT"

if python3 scripts/data_generation/generate_orders.py "$BATCH_DATE" 50 >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Orders generated"
else
    log ERROR "Order generation failed"
    exit 1
fi

if python3 scripts/data_generation/generate_stock.py "$BATCH_DATE" >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Stock snapshot generated"
else
    log ERROR "Stock generation failed"
    exit 1
fi

# ===========================================================================
# STEP 2: Ingest to HDFS
# ===========================================================================
log INFO "Step 2: Ingesting data to HDFS..."

if python3 scripts/ingestion/ingest_to_hdfs.py "$BATCH_DATE" >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Data ingested to HDFS"
else
    log ERROR "HDFS ingestion failed"
    exit 1
fi

# ===========================================================================
# STEP 3: Repair Hive Partitions
# ===========================================================================
log INFO "Step 3: Repairing Hive partitions..."

docker exec trino trino --execute "MSCK REPAIR TABLE hive.procurement.raw_orders" >> "$LOG_FILE" 2>&1
docker exec trino trino --execute "MSCK REPAIR TABLE hive.procurement.raw_stock" >> "$LOG_FILE" 2>&1

log SUCCESS "Partitions repaired"

# ===========================================================================
# STEP 4: Aggregate Orders
# ===========================================================================
log INFO "Step 4: Aggregating orders by SKU..."

AGGREGATE_QUERY="INSERT INTO hive.procurement.aggregated_orders
SELECT 
    sku,
    SUM(quantity) AS total_quantity,
    SUM(total_amount) AS total_revenue,
    COUNT(DISTINCT order_id) AS num_orders,
    COUNT(DISTINCT store_id) AS num_stores,
    CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
    '${BATCH_DATE}' AS batch_date
FROM hive.procurement.raw_orders
WHERE batch_date = '${BATCH_DATE}'
GROUP BY sku"

if docker exec trino trino --catalog hive --schema procurement --execute "$AGGREGATE_QUERY" >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Orders aggregated"
else
    log ERROR "Order aggregation failed"
    exit 1
fi

# ===========================================================================
# STEP 5: Calculate Net Demand
# ===========================================================================
log INFO "Step 5: Calculating net demand..."

# Note: This is a simplified version. For production, use the full SQL from trino_net_demand.sql
NET_DEMAND_QUERY="INSERT INTO hive.procurement.net_demand
WITH order_aggregates AS (
    SELECT sku, total_quantity AS aggregated_orders
    FROM hive.procurement.aggregated_orders WHERE batch_date = '${BATCH_DATE}'
),
stock_levels AS (
    SELECT warehouse_id, sku, available_qty, reserved_qty
    FROM hive.procurement.raw_stock WHERE batch_date = '${BATCH_DATE}'
),
inventory_with_demand AS (
    SELECT s.warehouse_id, s.sku,
        COALESCE(o.aggregated_orders, 0) AS aggregated_orders,
        s.available_qty, s.reserved_qty,
        COALESCE(r.safety_stock_qty, 0) AS safety_stock,
        GREATEST(0, COALESCE(o.aggregated_orders, 0) + COALESCE(r.safety_stock_qty, 0) - (s.available_qty - s.reserved_qty)) AS net_demand_raw
    FROM stock_levels s
    LEFT JOIN order_aggregates o ON s.sku = o.sku
    LEFT JOIN postgresql.master_data.warehouse_inventory_rules r ON s.warehouse_id = r.warehouse_id AND s.sku = r.sku
),
demand_with_suppliers AS (
    SELECT i.warehouse_id, i.sku, i.aggregated_orders, i.available_qty, i.reserved_qty, i.safety_stock, i.net_demand_raw,
        sp.supplier_id, sp.pack_size, sp.minimum_order_qty, sp.lead_time_days,
        CASE WHEN i.net_demand_raw > 0 THEN CAST(CEIL(CAST(i.net_demand_raw AS DOUBLE) / sp.pack_size) * sp.pack_size AS INTEGER) ELSE 0 END AS net_demand_rounded
    FROM inventory_with_demand i
    LEFT JOIN postgresql.master_data.supplier_products sp ON i.sku = sp.sku AND sp.is_preferred_supplier = true
    WHERE i.net_demand_raw > 0
)
SELECT sku, warehouse_id, aggregated_orders, available_qty, reserved_qty, safety_stock, net_demand_raw,
    supplier_id, pack_size, minimum_order_qty, lead_time_days, net_demand_rounded,
    CASE WHEN net_demand_rounded >= minimum_order_qty THEN net_demand_rounded WHEN net_demand_rounded > 0 THEN minimum_order_qty ELSE 0 END AS order_quantity,
    CAST(current_timestamp AS VARCHAR) AS processing_timestamp,
    '${BATCH_DATE}' AS batch_date
FROM demand_with_suppliers WHERE supplier_id IS NOT NULL"

if docker exec trino trino --catalog hive --schema procurement --execute "$NET_DEMAND_QUERY" >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Net demand calculated"
else
    log ERROR "Net demand calculation failed"
    exit 1
fi

# ===========================================================================
# STEP 6: Generate Supplier Orders
# ===========================================================================
log INFO "Step 6: Generating supplier order files..."

if python3 scripts/orchestration/generate_supplier_orders.py "$BATCH_DATE" >> "$LOG_FILE" 2>&1; then
    log SUCCESS "Supplier orders generated"
else
    log ERROR "Supplier order generation failed"
    exit 1
fi

# ===========================================================================
# SUMMARY
# ===========================================================================
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo "======================================================================" | tee -a "$LOG_FILE"
echo "PIPELINE EXECUTION SUMMARY" | tee -a "$LOG_FILE"
echo "======================================================================" | tee -a "$LOG_FILE"
echo "Batch Date: $BATCH_DATE" | tee -a "$LOG_FILE"
log SUCCESS "Pipeline completed successfully"
echo "Duration: ${DURATION} seconds" | tee -a "$LOG_FILE"
echo "Log File: $LOG_FILE" | tee -a "$LOG_FILE"
echo "======================================================================" | tee -a "$LOG_FILE"

exit 0