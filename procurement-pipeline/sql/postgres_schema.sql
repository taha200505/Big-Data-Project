-- ============================================================================
-- PostgreSQL Master Data Schema for Procurement Pipeline
-- Moroccan Grocery Retail Context
-- ============================================================================

\c postgres_admin

SET search_path TO master_data, public;

-- ============================================================================
-- 1. SUPPLIERS
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.suppliers (
    supplier_id VARCHAR(20) PRIMARY KEY,
    supplier_name VARCHAR(200) NOT NULL,
    supplier_city VARCHAR(100) NOT NULL,
    contact_email VARCHAR(200),
    contact_phone VARCHAR(20),
    payment_terms_days INTEGER DEFAULT 30,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE master_data.suppliers IS 'Moroccan suppliers providing products to retail network';
COMMENT ON COLUMN master_data.suppliers.payment_terms_days IS 'Payment terms in days (e.g., Net 30)';

-- ============================================================================
-- 2. PRODUCT CATEGORIES
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.product_categories (
    category_id VARCHAR(20) PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL,
    category_name_ar VARCHAR(100),
    description TEXT,
    parent_category_id VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE master_data.product_categories IS 'Product hierarchy for grocery items';

-- ============================================================================
-- 3. PRODUCTS
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.products (
    sku VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    product_name_ar VARCHAR(200),
    category_id VARCHAR(20) REFERENCES master_data.product_categories(category_id),
    unit_of_measure VARCHAR(20) NOT NULL, -- kg, L, unit, pack
    unit_price_mad NUMERIC(10, 2) NOT NULL,
    barcode VARCHAR(50),
    is_perishable BOOLEAN DEFAULT FALSE,
    shelf_life_days INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE master_data.products IS 'Product master catalog for Moroccan grocery items';
COMMENT ON COLUMN master_data.products.unit_price_mad IS 'Retail price in Moroccan Dirhams';
COMMENT ON COLUMN master_data.products.is_perishable IS 'Whether product requires cold chain';

CREATE INDEX idx_products_category ON master_data.products(category_id);
CREATE INDEX idx_products_name ON master_data.products USING gin(product_name gin_trgm_ops);

-- ============================================================================
-- 4. SUPPLIER PRODUCTS (Catalog)
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.supplier_products (
    supplier_product_id SERIAL PRIMARY KEY,
    supplier_id VARCHAR(20) REFERENCES master_data.suppliers(supplier_id),
    sku VARCHAR(20) REFERENCES master_data.products(sku),
    supplier_sku VARCHAR(50),
    cost_price_mad NUMERIC(10, 2) NOT NULL,
    pack_size INTEGER NOT NULL DEFAULT 1,
    minimum_order_qty INTEGER NOT NULL DEFAULT 1,
    lead_time_days INTEGER NOT NULL DEFAULT 1,
    is_preferred_supplier BOOLEAN DEFAULT FALSE,
    last_purchase_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(supplier_id, sku)
);

COMMENT ON TABLE master_data.supplier_products IS 'Supplier catalog mapping with procurement constraints';
COMMENT ON COLUMN master_data.supplier_products.pack_size IS 'Units per pack (e.g., 12 bottles per case)';
COMMENT ON COLUMN master_data.supplier_products.minimum_order_qty IS 'MOQ in packs';
COMMENT ON COLUMN master_data.supplier_products.lead_time_days IS 'Delivery lead time in business days';

CREATE INDEX idx_supplier_products_sku ON master_data.supplier_products(sku);
CREATE INDEX idx_supplier_products_supplier ON master_data.supplier_products(supplier_id);

-- ============================================================================
-- 5. WAREHOUSES
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.warehouses (
    warehouse_id VARCHAR(20) PRIMARY KEY,
    warehouse_name VARCHAR(100) NOT NULL,
    warehouse_city VARCHAR(100) NOT NULL,
    warehouse_address TEXT,
    warehouse_type VARCHAR(50) DEFAULT 'distribution', -- distribution, cold_storage
    capacity_cubic_meters NUMERIC(12, 2),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE master_data.warehouses IS 'Distribution centers across Morocco';

-- ============================================================================
-- 6. WAREHOUSE INVENTORY RULES
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.warehouse_inventory_rules (
    rule_id SERIAL PRIMARY KEY,
    warehouse_id VARCHAR(20) REFERENCES master_data.warehouses(warehouse_id),
    sku VARCHAR(20) REFERENCES master_data.products(sku),
    safety_stock_qty INTEGER NOT NULL DEFAULT 0,
    max_stock_qty INTEGER,
    reorder_point INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(warehouse_id, sku)
);

COMMENT ON TABLE master_data.warehouse_inventory_rules IS 'Safety stock and reorder thresholds per warehouse';
COMMENT ON COLUMN master_data.warehouse_inventory_rules.safety_stock_qty IS 'Minimum stock buffer to maintain';
COMMENT ON COLUMN master_data.warehouse_inventory_rules.reorder_point IS 'Stock level triggering replenishment';

CREATE INDEX idx_warehouse_rules_sku ON master_data.warehouse_inventory_rules(sku);
CREATE INDEX idx_warehouse_rules_warehouse ON master_data.warehouse_inventory_rules(warehouse_id);

-- ============================================================================
-- 7. POINT OF SALE (Stores)
-- ============================================================================
CREATE TABLE IF NOT EXISTS master_data.stores (
    store_id VARCHAR(20) PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
    store_city VARCHAR(100) NOT NULL,
    store_address TEXT,
    warehouse_id VARCHAR(20) REFERENCES master_data.warehouses(warehouse_id),
    is_active BOOLEAN DEFAULT TRUE,
    opened_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE master_data.stores IS 'Retail stores (points of sale) across Moroccan cities';

-- ============================================================================
-- 8. AUDIT LOG
-- ============================================================================
CREATE TABLE IF NOT EXISTS audit.pipeline_runs (
    run_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_date DATE NOT NULL,
    pipeline_stage VARCHAR(50) NOT NULL, -- ingestion, aggregation, net_demand, order_generation
    status VARCHAR(20) NOT NULL, -- success, failed, running
    records_processed INTEGER,
    error_message TEXT,
    execution_time_seconds NUMERIC(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE audit.pipeline_runs IS 'Audit trail of daily batch pipeline executions';

CREATE INDEX idx_pipeline_runs_date ON audit.pipeline_runs(run_date);
CREATE INDEX idx_pipeline_runs_status ON audit.pipeline_runs(status);

-- ============================================================================
-- 9. DATA QUALITY EXCEPTIONS
-- ============================================================================
CREATE TABLE IF NOT EXISTS audit.data_quality_exceptions (
    exception_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id UUID REFERENCES audit.pipeline_runs(run_id),
    exception_date DATE NOT NULL,
    exception_type VARCHAR(100) NOT NULL, -- missing_supplier, abnormal_demand, missing_file
    sku VARCHAR(20),
    store_id VARCHAR(20),
    exception_detail TEXT,
    severity VARCHAR(20) DEFAULT 'warning', -- critical, warning, info
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE audit.data_quality_exceptions IS 'Data quality issues detected during pipeline execution';

CREATE INDEX idx_exceptions_date ON audit.data_quality_exceptions(exception_date);
CREATE INDEX idx_exceptions_type ON audit.data_quality_exceptions(exception_type);
CREATE INDEX idx_exceptions_severity ON audit.data_quality_exceptions(severity);

-- ============================================================================
-- GRANTS
-- ============================================================================
GRANT USAGE ON SCHEMA master_data TO postgres_admin;
GRANT USAGE ON SCHEMA audit TO postgres_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA master_data TO postgres_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA audit TO postgres_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA master_data TO postgres_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA audit TO postgres_admin;