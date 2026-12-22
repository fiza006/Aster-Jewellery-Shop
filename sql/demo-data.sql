USE jewellery_shop;
-- Optional fictional inventory. Existing SKUs are not overwritten.
INSERT IGNORE INTO jewellery (sku,name,category,metal,weight_grams,price_pkr,stock) VALUES
 ('RNG-101','Aster Ring','Ring','Gold 18K',3.100,42500.00,8),
 ('NEC-201','Luna Pendant','Necklace','Silver 925',6.700,9500.00,12),
 ('EAR-301','Pearl Studs','Earrings','Silver 925',2.300,5500.00,3),
 ('BRC-401','Mira Bracelet','Bracelet','Gold 18K',4.800,62000.00,5),
 ('RNG-102','Opal Halo Ring','Ring','Silver 925',2.700,12000.00,2);
INSERT INTO customers(name,phone,email)
SELECT 'Ayesha Demo','0300-555-0101','ayesha@example.com'
WHERE NOT EXISTS (SELECT 1 FROM customers WHERE email='ayesha@example.com');
INSERT INTO customers(name,phone,email)
SELECT 'Hassan Demo','0300-555-0102','hassan@example.com'
WHERE NOT EXISTS (SELECT 1 FROM customers WHERE email='hassan@example.com');
