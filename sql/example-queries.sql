USE jewellery_shop;
SELECT sku,name,category,metal,weight_grams,price_pkr,stock
FROM jewellery WHERE name LIKE '%ring%' ORDER BY name;

SELECT o.id,c.name,o.status,o.created_at,o.total_pkr
FROM order_totals o JOIN customers c ON o.customer_id=c.id ORDER BY o.id DESC;

SELECT sku_at_order,name_at_order,quantity,unit_price_pkr,quantity*unit_price_pkr AS line_total
FROM order_items WHERE order_id=1;

SELECT sku,name,stock FROM jewellery WHERE stock<=3 ORDER BY stock,name;
