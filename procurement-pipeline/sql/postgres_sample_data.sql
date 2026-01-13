-- ============================================================================
-- Sample Master Data for Moroccan Grocery Procurement Pipeline
-- ============================================================================

\c postgres_admin
SET search_path TO master_data, public;

-- ============================================================================
-- 1. SUPPLIERS (Moroccan suppliers)
-- ============================================================================
INSERT INTO master_data.suppliers (supplier_id, supplier_name, supplier_city, contact_email, contact_phone, payment_terms_days) VALUES
('SUP001', 'Centrale Laitiere du Maroc', 'Casablanca', 'contact@centralelaitiere.ma', '+212-522-123456', 30),
('SUP002', 'Huileries du Souss Belhassan', 'Agadir', 'export@huilsouss.ma', '+212-528-234567', 45),
('SUP003', 'Cosumar Sucre', 'Casablanca', 'commercial@cosumar.ma', '+212-522-345678', 30),
('SUP004', 'Unimer Conserves', 'Safi', 'sales@unimer.ma', '+212-524-456789', 30),
('SUP005', 'Moulins Azzouz', 'Fes', 'info@moulinsazzouz.ma', '+212-535-567890', 30),
('SUP006', 'Marjane Holding Produits Frais', 'Rabat', 'b2b@marjane.ma', '+212-537-678901', 15),
('SUP007', 'Atlas Olive Oil', 'Meknes', 'export@atlasolive.ma', '+212-535-789012', 45),
('SUP008', 'Bimo Biscuits', 'Casablanca', 'commercial@bimo.ma', '+212-522-890123', 30),
('SUP009', 'Dari Couspate', 'Casablanca', 'sales@dari.ma', '+212-522-901234', 30),
('SUP010', 'Aicha Legumes', 'El Jadida', 'contact@aicha.ma', '+212-523-012345', 30)
ON CONFLICT (supplier_id) DO NOTHING;

-- ============================================================================
-- 2. PRODUCT CATEGORIES
-- ============================================================================
INSERT INTO master_data.product_categories (category_id, category_name, category_name_ar, description) VALUES
('CAT001', 'Dairy Products', 'منتجات الألبان', 'Milk, yogurt, cheese'),
('CAT002', 'Oils and Fats', 'الزيوت والدهون', 'Olive oil, vegetable oil, butter'),
('CAT003', 'Sugar and Sweeteners', 'السكر والمحليات', 'Sugar, honey'),
('CAT004', 'Canned Goods', 'المعلبات', 'Sardines, tuna, vegetables'),
('CAT005', 'Grains and Flours', 'الحبوب والدقيق', 'Flour, couscous, pasta'),
('CAT006', 'Beverages', 'المشروبات', 'Tea, coffee, juice'),
('CAT007', 'Bakery', 'المخبوزات', 'Bread, biscuits'),
('CAT008', 'Fresh Produce', 'المنتجات الطازجة', 'Fruits, vegetables'),
('CAT009', 'Dried Fruits and Nuts', 'الفواكه المجففة', 'Dates, almonds, raisins'),
('CAT010', 'Spices and Condiments', 'البهارات والتوابل', 'Cumin, paprika, salt')
ON CONFLICT (category_id) DO NOTHING;

-- ============================================================================
-- 3. PRODUCTS (Moroccan grocery items)
-- ============================================================================
INSERT INTO master_data.products (sku, product_name, product_name_ar, category_id, unit_of_measure, unit_price_mad, is_perishable, shelf_life_days) VALUES
-- Dairy
('SKU001', 'Centrale Laitiere Milk 1L', 'حليب سنترال 1 لتر', 'CAT001', 'L', 7.50, TRUE, 7),
('SKU002', 'Danone Yogurt 125g', 'دانون زبادي 125 جرام', 'CAT001', 'unit', 3.00, TRUE, 14),
('SKU003', 'Fromage de Chefchaouen 200g', 'جبن شفشاون 200 جرام', 'CAT001', 'unit', 25.00, TRUE, 30),

-- Oils
('SKU004', 'Huile Belhassan Olive Oil 1L', 'زيت زيتون بلحسن 1 لتر', 'CAT002', 'L', 85.00, FALSE, 730),
('SKU005', 'Lesieur Vegetable Oil 2L', 'زيت ليزيور 2 لتر', 'CAT002', 'L', 42.00, FALSE, 365),

-- Sugar
('SKU006', 'Cosumar White Sugar 1kg', 'سكر كوسمار 1 كيلو', 'CAT003', 'kg', 8.50, FALSE, 365),

-- Canned goods
('SKU007', 'Unimer Sardines in Oil 125g', 'سردين يونيمار 125 جرام', 'CAT004', 'unit', 12.00, FALSE, 1095),
('SKU008', 'Aicha Tomato Paste 400g', 'معجون طماطم عائشة 400 جرام', 'CAT004', 'unit', 6.50, FALSE, 730),

-- Grains and Flours
('SKU009', 'Azzouz Wheat Flour 1kg', 'دقيق القمح أزوز 1 كيلو', 'CAT005', 'kg', 5.00, FALSE, 180),
('SKU010', 'Dari Couscous Medium 1kg', 'كسكس داري 1 كيلو', 'CAT005', 'kg', 12.00, FALSE, 365),
('SKU011', 'Tria Pasta 500g', 'معكرونة تريا 500 جرام', 'CAT005', 'pack', 7.00, FALSE, 365),

-- Beverages
('SKU012', 'Sultan Tea 200g', 'شاي السلطان 200 جرام', 'CAT006', 'pack', 18.00, FALSE, 730),
('SKU013', 'Nescafe Coffee 100g', 'نسكافيه 100 جرام', 'CAT006', 'unit', 35.00, FALSE, 730),

-- Bakery
('SKU014', 'Bimo Petit Beurre 200g', 'بيمو بسكويت 200 جرام', 'CAT007', 'pack', 10.00, FALSE, 180),

-- Fresh Produce
('SKU015', 'Fresh Tomatoes', 'طماطم طازجة', 'CAT008', 'kg', 6.00, TRUE, 5),
('SKU016', 'Fresh Potatoes', 'بطاطس طازجة', 'CAT008', 'kg', 4.00, TRUE, 14),
('SKU017', 'Fresh Onions', 'بصل طازج', 'CAT008', 'kg', 5.00, TRUE, 21),

-- Dried Fruits
('SKU018', 'Medjool Dates 500g', 'تمر مجهول 500 جرام', 'CAT009', 'pack', 45.00, FALSE, 365),
('SKU019', 'Almonds 250g', 'لوز 250 جرام', 'CAT009', 'pack', 38.00, FALSE, 365),

-- Spices
('SKU020', 'Cumin Powder 100g', 'كمون مطحون 100 جرام', 'CAT010', 'pack', 12.00, FALSE, 365)
ON CONFLICT (sku) DO NOTHING;

-- ============================================================================
-- 4. SUPPLIER PRODUCTS (Catalog with constraints)
-- ============================================================================
INSERT INTO master_data.supplier_products (supplier_id, sku, supplier_sku, cost_price_mad, pack_size, minimum_order_qty, lead_time_days, is_preferred_supplier) VALUES
-- Centrale Laitiere (Dairy)
('SUP001', 'SKU001', 'CL-MILK-1L', 6.00, 12, 5, 1, TRUE),
('SUP001', 'SKU002', 'CL-YOG-125', 2.20, 24, 3, 1, TRUE),
('SUP001', 'SKU003', 'CL-CHE-200', 20.00, 10, 2, 2, TRUE),

-- Huileries du Souss (Oils)
('SUP002', 'SKU004', 'HSB-OLIVE-1L', 70.00, 6, 2, 3, TRUE),
('SUP007', 'SKU004', 'AO-OLIVE-1L', 72.00, 6, 3, 2, FALSE),
('SUP002', 'SKU005', 'HSB-VEG-2L', 35.00, 6, 3, 2, FALSE),

-- Cosumar (Sugar)
('SUP003', 'SKU006', 'CSM-SUG-1K', 7.00, 20, 10, 2, TRUE),

-- Unimer (Canned)
('SUP004', 'SKU007', 'UNI-SAR-125', 9.50, 48, 2, 2, TRUE),
('SUP010', 'SKU008', 'AIC-TOM-400', 5.00, 24, 3, 1, TRUE),

-- Moulins Azzouz (Flour)
('SUP005', 'SKU009', 'MAZ-FLR-1K', 4.00, 25, 10, 1, TRUE),

-- Dari (Couscous)
('SUP009', 'SKU010', 'DAR-CSC-1K', 9.50, 12, 5, 1, TRUE),
('SUP009', 'SKU011', 'DAR-PST-500', 5.50, 20, 4, 1, TRUE),

-- Beverages
('SUP006', 'SKU012', 'MJ-TEA-200', 15.00, 12, 3, 1, TRUE),
('SUP006', 'SKU013', 'MJ-COF-100', 30.00, 12, 2, 1, TRUE),

-- Bimo (Bakery)
('SUP008', 'SKU014', 'BIM-BIS-200', 8.00, 24, 5, 1, TRUE),

-- Fresh Produce
('SUP006', 'SKU015', 'MJ-TOM-KG', 4.50, 1, 50, 1, TRUE),
('SUP006', 'SKU016', 'MJ-POT-KG', 3.00, 1, 100, 1, TRUE),
('SUP006', 'SKU017', 'MJ-ONI-KG', 3.80, 1, 80, 1, TRUE),

-- Dried Fruits
('SUP006', 'SKU018', 'MJ-DAT-500', 38.00, 10, 2, 2, TRUE),
('SUP006', 'SKU019', 'MJ-ALM-250', 32.00, 12, 2, 2, TRUE),

-- Spices
('SUP006', 'SKU020', 'MJ-CUM-100', 10.00, 20, 3, 1, TRUE)
ON CONFLICT (supplier_id, sku) DO NOTHING;

-- ============================================================================
-- 5. WAREHOUSES
-- ============================================================================
INSERT INTO master_data.warehouses (warehouse_id, warehouse_name, warehouse_city, warehouse_type, capacity_cubic_meters) VALUES
('WH001', 'Casablanca Distribution Center', 'Casablanca', 'distribution', 15000.00),
('WH002', 'Rabat Cold Storage Hub', 'Rabat', 'cold_storage', 8000.00),
('WH003', 'Tanger Logistics Center', 'Tanger', 'distribution', 10000.00)
ON CONFLICT (warehouse_id) DO NOTHING;

-- ============================================================================
-- 6. WAREHOUSE INVENTORY RULES
-- ============================================================================
INSERT INTO master_data.warehouse_inventory_rules (warehouse_id, sku, safety_stock_qty, max_stock_qty, reorder_point) VALUES
-- Casablanca Warehouse
('WH001', 'SKU001', 100, 1000, 200),
('WH001', 'SKU002', 200, 2000, 400),
('WH001', 'SKU004', 50, 500, 100),
('WH001', 'SKU006', 500, 5000, 1000),
('WH001', 'SKU007', 300, 3000, 600),
('WH001', 'SKU009', 400, 4000, 800),
('WH001', 'SKU010', 150, 1500, 300),
('WH001', 'SKU012', 100, 1000, 200),
('WH001', 'SKU015', 80, 500, 150),
('WH001', 'SKU016', 150, 800, 250),

-- Rabat Warehouse (Cold Storage - focus on perishables)
('WH002', 'SKU001', 80, 800, 150),
('WH002', 'SKU002', 150, 1500, 300),
('WH002', 'SKU003', 50, 400, 100),
('WH002', 'SKU015', 100, 600, 180),
('WH002', 'SKU016', 120, 700, 200),

-- Tanger Warehouse
('WH003', 'SKU001', 60, 600, 120),
('WH003', 'SKU006', 300, 3000, 600),
('WH003', 'SKU009', 250, 2500, 500),
('WH003', 'SKU010', 100, 1000, 200),
('WH003', 'SKU012', 80, 800, 150)
ON CONFLICT (warehouse_id, sku) DO NOTHING;

-- ============================================================================
-- 7. STORES (Points of Sale)
-- ============================================================================
INSERT INTO master_data.stores (store_id, store_name, store_city, warehouse_id, opened_date) VALUES
('STORE001', 'Marjane Casablanca Anfa', 'Casablanca', 'WH001', '2018-03-15'),
('STORE002', 'Marjane Rabat Agdal', 'Rabat', 'WH002', '2017-06-20'),
('STORE003', 'Carrefour Fes Borj', 'Fes', 'WH001', '2019-09-10'),
('STORE004', 'Atacadao Marrakech', 'Marrakech', 'WH001', '2020-01-25'),
('STORE005', 'Marjane Tanger City Center', 'Tanger', 'WH003', '2016-11-05'),
('STORE006', 'Carrefour Casablanca Maarif', 'Casablanca', 'WH001', '2015-04-12'),
('STORE007', 'Aswak Assalam Rabat', 'Rabat', 'WH002', '2018-08-30'),
('STORE008', 'BIM Fes Medina', 'Fes', 'WH001', '2021-02-14'),
('STORE009', 'Marjane Agadir Marina', 'Agadir', 'WH001', '2019-07-22'),
('STORE010', 'Carrefour Tanger Marina', 'Tanger', 'WH003', '2020-05-18')
ON CONFLICT (store_id) DO NOTHING;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Suppliers' as entity, COUNT(*) as count FROM master_data.suppliers
UNION ALL
SELECT 'Categories', COUNT(*) FROM master_data.product_categories
UNION ALL
SELECT 'Products', COUNT(*) FROM master_data.products
UNION ALL
SELECT 'Supplier Products', COUNT(*) FROM master_data.supplier_products
UNION ALL
SELECT 'Warehouses', COUNT(*) FROM master_data.warehouses
UNION ALL
SELECT 'Inventory Rules', COUNT(*) FROM master_data.warehouse_inventory_rules
UNION ALL
SELECT 'Stores', COUNT(*) FROM master_data.stores;