-- ASTER JEWELLERY | SQL USED IN THE APPLICATION
-- Companion to Aster_Jewellery_Database_Setup.sql (database and tables).
-- Sections 1 to 9 list the exact SQL passed to MySQL by the Flask app
-- and its launcher. The SQL is commented out for safe review.
-- %s is a placeholder: Python supplies each value separately.
-- db.py executes these statements. For order placement/cancellation,
-- it starts a transaction, commits on success, and rolls back on error.
-- Order placement repeats the lock/insert/deduct steps per cart item.
-- Cancellation repeats the stock restoration step per order item.
-- Only the read-only Workbench examples at the end are executable.

-- 1. Login and first-run setup
-- -----------------------------------------------------------------
-- 1.1 Find the administrator for login or decide if first-run setup is needed (the app verifies the hash in Python).
-- Source: app.py:119
-- | SELECT id,username,password_hash FROM admins LIMIT 1

-- 1.2 Create the first administrator; values: username, password hash.
-- Source: app.py:131
-- | INSERT INTO admins(username,password_hash) VALUES(%s,%s)

-- 2. Dashboard
-- -----------------------------------------------------------------
-- 2.1 Count catalogue entries, customers, placed orders and low-stock catalogue entries.
-- Source: app.py:156
-- | SELECT (SELECT COUNT(*) FROM jewellery) AS pieces,
-- |             (SELECT COUNT(*) FROM customers) AS customers,
-- |             (SELECT COUNT(*) FROM shop_orders WHERE status='Placed') AS orders,
-- |             (SELECT COUNT(*) FROM jewellery WHERE stock<=3) AS low_stock

-- 2.2 Show up to six catalogue entries with stock at or below three.
-- Source: app.py:160
-- | SELECT id,sku,name,stock FROM jewellery WHERE stock<=3 ORDER BY stock,name LIMIT 6

-- 2.3 Show the five newest orders with customer names and calculated totals.
-- Source: app.py:161
-- | SELECT o.id,o.status,o.total_pkr,c.name FROM order_totals o
-- |                          JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC LIMIT 5

-- 3. Jewellery catalogue
-- -----------------------------------------------------------------
-- 3.1 Search the catalogue by SKU, name, category or metal; value: search text (empty lists all).
-- Source: app.py:169
-- | SELECT * FROM jewellery
-- |           WHERE LOCATE(%s,CONCAT_WS(' ',sku,name,category,metal))>0 ORDER BY name,id

-- 3.2 Load a catalogue item for editing; value: jewellery ID.
-- Source: app.py:177
-- | SELECT * FROM jewellery WHERE id=%s

-- 3.3 Edit an item; values: SKU, name, category, metal, weight in grams, price in PKR, stock, jewellery ID.
-- Source: app.py:189
-- | UPDATE jewellery SET sku=%s,name=%s,category=%s,metal=%s,
-- |                              weight_grams=%s,price_pkr=%s,stock=%s WHERE id=%s

-- 3.4 Add an item; values: SKU, name, category, metal, weight in grams, price in PKR, stock.
-- Source: app.py:192
-- | INSERT INTO jewellery(sku,name,category,metal,weight_grams,price_pkr,stock)
-- |                              VALUES(%s,%s,%s,%s,%s,%s,%s)

-- 4. Customers
-- -----------------------------------------------------------------
-- 4.1 Search customers by name, phone or email; value: search text (empty lists all).
-- Source: app.py:209
-- | SELECT * FROM customers
-- |             WHERE LOCATE(%s,CONCAT_WS(' ',name,phone,email))>0 ORDER BY name,id

-- 4.2 Load a customer for editing; value: customer ID.
-- Source: app.py:217
-- | SELECT * FROM customers WHERE id=%s

-- 4.3 Edit a customer; values: name, phone, email, customer ID.
-- Source: app.py:229
-- | UPDATE customers SET name=%s,phone=%s,email=%s WHERE id=%s

-- 4.4 Add a customer; values: name, phone, email.
-- Source: app.py:231
-- | INSERT INTO customers(name,phone,email) VALUES(%s,%s,%s)

-- 5. Order list
-- -----------------------------------------------------------------
-- 5.1 List orders with their calculated totals and customer names, newest first.
-- Source: app.py:242
-- | SELECT o.*,c.name FROM order_totals o
-- |             JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC

-- 6. Place an order
-- -----------------------------------------------------------------
-- 6.1 Confirm the customer exists; value: customer ID.
-- Source: app.py:263
-- | SELECT id FROM customers WHERE id=%s

-- 6.2 Create the order header; value: customer ID. The connector returns the new order ID.
-- Source: app.py:265
-- | INSERT INTO shop_orders(customer_id) VALUES(%s)

-- 6.3 Lock and read an item before checking stock; value: jewellery ID.
-- Source: app.py:268
-- | SELECT sku,name,price_pkr,stock FROM jewellery
-- |                                         WHERE id=%s FOR UPDATE

-- 6.4 Save an order line using the price at purchase time; values: order ID, jewellery ID, SKU, name, quantity, unit price.
-- Source: app.py:273
-- | INSERT INTO order_items(order_id,jewellery_id,sku_at_order,name_at_order,quantity,unit_price_pkr)
-- |                                  VALUES(%s,%s,%s,%s,%s,%s)

-- 6.5 Deduct stock; values: ordered quantity, jewellery ID.
-- Source: app.py:276
-- | UPDATE jewellery SET stock=stock-%s WHERE id=%s

-- 6.6 Populate the customer choices on the order form.
-- Source: app.py:282
-- | SELECT id,name,phone FROM customers ORDER BY name,id

-- 6.7 Populate the jewellery choices with items that are in stock.
-- Source: app.py:283
-- | SELECT id,sku,name,price_pkr,stock FROM jewellery WHERE stock>0 ORDER BY name,id

-- 7. Order details
-- -----------------------------------------------------------------
-- 7.1 Fetch the order, its total and customer name; value: order ID.
-- Source: app.py:288
-- | SELECT o.*,c.name FROM order_totals o
-- |             JOIN customers c ON c.id=o.customer_id WHERE o.id=%s

-- 7.2 Fetch the saved line items; value: order ID.
-- Source: app.py:292
-- | SELECT * FROM order_items WHERE order_id=%s ORDER BY sku_at_order

-- 8. Cancel an order
-- -----------------------------------------------------------------
-- 8.1 Mark a placed order as cancelled; value: order ID. The app requires exactly one changed row.
-- Source: app.py:300
-- | UPDATE shop_orders SET status='Cancelled' WHERE id=%s AND status='Placed'

-- 8.2 Find the quantities that must be returned to stock; value: order ID.
-- Source: app.py:303
-- | SELECT jewellery_id,quantity FROM order_items WHERE order_id=%s ORDER BY jewellery_id

-- 8.3 Restore stock for a line item; values: returned quantity, jewellery ID.
-- Source: app.py:304
-- | UPDATE jewellery SET stock=stock+%s WHERE id=%s

-- 9. Windows launcher
-- -----------------------------------------------------------------
-- 9.1 Check that MySQL is reachable and the admins table is accessible.
-- Source: launch_local_windows.py:41
-- | SELECT COUNT(*) FROM admins

-- 10. Read-only Workbench examples
-- These are copies of app queries, with a literal search value
-- substituted for %s in the catalogue example.
USE jewellery_shop;

-- Low-stock catalogue items
SELECT id,sku,name,stock FROM jewellery WHERE stock<=3 ORDER BY stock,name LIMIT 6;

-- Catalogue search (empty string shows all)
SELECT * FROM jewellery
          WHERE LOCATE('',CONCAT_WS(' ',sku,name,category,metal))>0 ORDER BY name,id;

-- Order list and totals
SELECT o.*,c.name FROM order_totals o
            JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC;
