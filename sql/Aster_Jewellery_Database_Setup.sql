-- ASTER JEWELLERY | DATABASE SETUP
-- MySQL Community Server 8.4 | Schema: jewellery_shop
--
-- In MySQL Workbench, connect as a database administrator, open this
-- file with File > Open SQL Script, then execute the whole script.
-- The read-only demo account cannot create tables or views.
--
-- This script preserves existing rows. It creates missing tables and
-- refreshes the order totals view; it does not migrate old table definitions.
-- No database accounts, passwords, or sample records are included.
-- Create the first application administrator from the app's setup page.
--
-- 1. Create and select the database
CREATE DATABASE IF NOT EXISTS jewellery_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE jewellery_shop;

-- 2. Application administrator (one account; password hash only)
CREATE TABLE IF NOT EXISTS admins (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(40) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  singleton TINYINT NOT NULL DEFAULT 1 UNIQUE,
  CHECK (singleton = 1)
) ENGINE=InnoDB;

-- 3. Jewellery catalogue, unit prices, and stock
CREATE TABLE IF NOT EXISTS jewellery (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  sku VARCHAR(24) NOT NULL UNIQUE,
  name VARCHAR(80) NOT NULL,
  category VARCHAR(40) NOT NULL,
  metal VARCHAR(40) NOT NULL,
  weight_grams DECIMAL(10,3) NOT NULL CHECK (weight_grams > 0),
  price_pkr DECIMAL(12,2) NOT NULL CHECK (price_pkr > 0),
  stock INT NOT NULL CHECK (stock >= 0),
  INDEX ix_jewellery_name (name)
) ENGINE=InnoDB;

-- 4. Customer records
CREATE TABLE IF NOT EXISTS customers (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(80) NOT NULL,
  phone VARCHAR(32) NOT NULL,
  email VARCHAR(120) NOT NULL DEFAULT '',
  INDEX ix_customers_name(name)
) ENGINE=InnoDB;

-- 5. Orders linked to customers
CREATE TABLE IF NOT EXISTS shop_orders (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  customer_id BIGINT NOT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'Placed',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CHECK (status IN ('Placed','Cancelled')),
  FOREIGN KEY (customer_id) REFERENCES customers(id)
) ENGINE=InnoDB;

-- 6. Order lines linked to orders and jewellery, with prices at order time
CREATE TABLE IF NOT EXISTS order_items (
  order_id BIGINT NOT NULL,
  jewellery_id BIGINT NOT NULL,
  sku_at_order VARCHAR(24) NOT NULL,
  name_at_order VARCHAR(80) NOT NULL,
  quantity INT NOT NULL CHECK (quantity BETWEEN 1 AND 1000),
  unit_price_pkr DECIMAL(12,2) NOT NULL CHECK (unit_price_pkr > 0),
  PRIMARY KEY (order_id, jewellery_id),
  FOREIGN KEY (order_id) REFERENCES shop_orders(id),
  FOREIGN KEY (jewellery_id) REFERENCES jewellery(id)
) ENGINE=InnoDB;

-- 7. Order totals calculated from the saved order lines
CREATE OR REPLACE VIEW order_totals AS
SELECT o.id, o.customer_id, o.status, o.created_at,
       COALESCE(SUM(oi.quantity*oi.unit_price_pkr),0) AS total_pkr
FROM shop_orders o LEFT JOIN order_items oi ON oi.order_id=o.id
GROUP BY o.id,o.customer_id,o.status,o.created_at;

-- Optional checks: run these separately after setup.
-- SHOW FULL TABLES FROM jewellery_shop;
-- SELECT * FROM jewellery_shop.order_totals ORDER BY id DESC LIMIT 10;
