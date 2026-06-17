PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS goods_shipments;
DROP TABLE IF EXISTS goods_receipts;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS cargo_types;
DROP TABLE IF EXISTS warehouses;

CREATE TABLE warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    address TEXT NOT NULL
);

CREATE TABLE cargo_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    unit TEXT NOT NULL DEFAULT 'шт'
);

CREATE TABLE employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    position TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('executor', 'controller')),
    phone TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE goods_receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_number TEXT NOT NULL UNIQUE,
    warehouse_id INTEGER NOT NULL,
    cargo_type_id INTEGER NOT NULL,
    quantity NUMERIC(12, 3) NOT NULL CHECK (quantity > 0),
    delivery_method TEXT NOT NULL CHECK (delivery_method IN ('sea', 'land')),
    vessel_number TEXT,
    receipt_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'registered' CHECK (status IN ('registered', 'verified', 'completed')),
    notes TEXT DEFAULT '',
    executor_id INTEGER NOT NULL,
    controller_id INTEGER NOT NULL,
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
    FOREIGN KEY (cargo_type_id) REFERENCES cargo_types(id),
    FOREIGN KEY (executor_id) REFERENCES employees(id),
    FOREIGN KEY (controller_id) REFERENCES employees(id),
    CHECK (
        (delivery_method = 'sea' AND vessel_number IS NOT NULL AND trim(vessel_number) != '')
        OR delivery_method = 'land'
    )
);

CREATE TABLE goods_shipments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_number TEXT NOT NULL UNIQUE,
    warehouse_id INTEGER NOT NULL,
    cargo_type_id INTEGER NOT NULL,
    quantity NUMERIC(12, 3) NOT NULL CHECK (quantity > 0),
    delivery_method TEXT NOT NULL CHECK (delivery_method IN ('sea', 'land')),
    vessel_number TEXT,
    shipment_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    destination TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'registered' CHECK (status IN ('registered', 'verified', 'completed')),
    notes TEXT DEFAULT '',
    executor_id INTEGER NOT NULL,
    controller_id INTEGER NOT NULL,
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
    FOREIGN KEY (cargo_type_id) REFERENCES cargo_types(id),
    FOREIGN KEY (executor_id) REFERENCES employees(id),
    FOREIGN KEY (controller_id) REFERENCES employees(id),
    CHECK (
        (delivery_method = 'sea' AND vessel_number IS NOT NULL AND trim(vessel_number) != '')
        OR delivery_method = 'land'
    )
);

CREATE INDEX idx_warehouses_city ON warehouses(city);
CREATE INDEX idx_cargo_types_name ON cargo_types(name);
CREATE INDEX idx_employees_role ON employees(role);
CREATE INDEX idx_goods_receipts_document_number ON goods_receipts(document_number);
CREATE INDEX idx_goods_receipts_warehouse_id ON goods_receipts(warehouse_id);
CREATE INDEX idx_goods_receipts_delivery_method ON goods_receipts(delivery_method);
CREATE INDEX idx_goods_shipments_document_number ON goods_shipments(document_number);
CREATE INDEX idx_goods_shipments_warehouse_id ON goods_shipments(warehouse_id);
CREATE INDEX idx_goods_shipments_delivery_method ON goods_shipments(delivery_method);
