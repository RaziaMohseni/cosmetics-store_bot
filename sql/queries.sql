-- ==========================================
-- COSMETICS STORE DATABASE
-- SQL QUERIES
-- University Database Project
-- ==========================================

-- 01. List all tables

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_type = 'BASE TABLE'
ORDER BY table_name;


-- 02. Display table contents
-- Use only with synthetic test data.

SELECT * FROM public.address;
SELECT * FROM public.brand;
SELECT * FROM public.cart;
SELECT * FROM public.cart_item;
SELECT * FROM public.category;

SELECT customer_id, full_name
FROM public.customer;

SELECT * FROM public.offer;
SELECT * FROM public.order_item;
SELECT * FROM public.order_status_history;
SELECT * FROM public.orders;
SELECT * FROM public.payment;
SELECT * FROM public.product;
SELECT * FROM public.product_skin_type;
SELECT * FROM public.review;

SELECT seller_id, shop_name
FROM public.seller;

SELECT * FROM public.skin_type;


-- 03. Display table columns

SELECT
    table_name,
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;


-- 04. Primary keys

SELECT
    conrelid::regclass AS table_name,
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'p'
AND connamespace = 'public'::regnamespace
ORDER BY table_name;


-- 05. Foreign keys

SELECT
    conrelid::regclass AS table_name,
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'f'
AND connamespace = 'public'::regnamespace
ORDER BY table_name;


-- 06. Unique constraints

SELECT
    conrelid::regclass AS table_name,
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'u'
AND connamespace = 'public'::regnamespace
ORDER BY table_name;


-- 07. Check constraints

SELECT
    conrelid::regclass AS table_name,
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'c'
AND connamespace = 'public'::regnamespace
ORDER BY table_name;


-- 08. Products with brands and categories

SELECT
    p.product_id,
    p.name AS product_name,
    b.name AS brand,
    c.name AS category
FROM public.product p
JOIN public.brand b
    ON p.brand_id = b.brand_id
JOIN public.category c
    ON p.category_id = c.category_id
ORDER BY p.product_id;


-- 09. Product prices and inventory

SELECT
    p.name AS product_name,
    s.shop_name,
    o.price,
    o.stock,
    o.expiry_date
FROM public.offer o
JOIN public.product p
    ON o.product_id = p.product_id
JOIN public.seller s
    ON o.seller_id = s.seller_id;


-- 10. Available products

SELECT
    p.name,
    o.price,
    o.stock
FROM public.product p
JOIN public.offer o
    ON p.product_id = o.product_id
WHERE o.stock > 0
AND o.expiry_date >= CURRENT_DATE;


-- 11. Products by skin type

SELECT
    p.name AS product_name,
    st.name AS skin_type
FROM public.product_skin_type pst
JOIN public.product p
    ON pst.product_id = p.product_id
JOIN public.skin_type st
    ON pst.skin_type_id = st.skin_type_id;


-- 12. Product search

SELECT
    product_id,
    name,
    description
FROM public.product
WHERE name ILIKE '%cream%';


-- 13. Shopping cart details

SELECT
    c.customer_id,
    ci.cart_id,
    p.name AS product_name,
    ci.quantity,
    o.price,
    ci.quantity * o.price AS total_price
FROM public.cart_item ci
JOIN public.cart c
    ON ci.cart_id = c.cart_id
JOIN public.product p
    ON ci.product_id = p.product_id
JOIN public.offer o
    ON ci.seller_id = o.seller_id
    AND ci.product_id = o.product_id;


-- 14. Shopping cart totals

SELECT
    ci.cart_id,
    SUM(ci.quantity * o.price) AS cart_total
FROM public.cart_item ci
JOIN public.offer o
    ON ci.seller_id = o.seller_id
    AND ci.product_id = o.product_id
GROUP BY ci.cart_id;


-- 15. Customer orders

SELECT
    o.order_id,
    o.customer_id,
    o.created_at
FROM public.orders o
ORDER BY o.created_at DESC;


-- 16. Order details

SELECT
    oi.order_id,
    p.name AS product_name,
    oi.quantity,
    oi.unit_price,
    oi.quantity * oi.unit_price AS subtotal
FROM public.order_item oi
JOIN public.product p
    ON oi.product_id = p.product_id;


-- 17. Order totals

SELECT
    order_id,
    SUM(quantity * unit_price) AS total_amount
FROM public.order_item
GROUP BY order_id;


-- 18. Payment information

SELECT
    payment_id,
    order_id,
    amount,
    method,
    paid_at,
    CASE
        WHEN paid_at IS NULL THEN 'Unpaid'
        ELSE 'Paid'
    END AS payment_status
FROM public.payment;


-- 19. Order status history

SELECT
    order_id,
    status,
    changed_at
FROM public.order_status_history
ORDER BY order_id, changed_at;


-- 20. Latest order status

SELECT DISTINCT ON (order_id)
    order_id,
    status,
    changed_at
FROM public.order_status_history
ORDER BY
    order_id,
    changed_at DESC,
    history_id DESC;


-- 21. Product reviews

SELECT
    p.name AS product_name,
    r.rating,
    r.body,
    r.created_at
FROM public.review r
JOIN public.order_item oi
    ON r.order_item_id = oi.order_item_id
JOIN public.product p
    ON oi.product_id = p.product_id;


-- 22. Average product rating

SELECT
    p.product_id,
    p.name,
    ROUND(AVG(r.rating), 2) AS average_rating
FROM public.product p
JOIN public.order_item oi
    ON p.product_id = oi.product_id
JOIN public.review r
    ON oi.order_item_id = r.order_item_id
GROUP BY p.product_id, p.name;


-- 23. Telegram account linking statistics

SELECT
    COUNT(*) AS total_customers,
    COUNT(telegram_id) AS linked_accounts
FROM public.customer;


-- 24. Total number of tables

SELECT COUNT(*) AS total_tables
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_type = 'BASE TABLE';


-- 25. Record count for each table

WITH table_counts AS (
    SELECT 'address' AS table_name, COUNT(*) AS total FROM public.address
    UNION ALL
    SELECT 'brand', COUNT(*) FROM public.brand
    UNION ALL
    SELECT 'cart', COUNT(*) FROM public.cart
    UNION ALL
    SELECT 'cart_item', COUNT(*) FROM public.cart_item
    UNION ALL
    SELECT 'category', COUNT(*) FROM public.category
    UNION ALL
    SELECT 'customer', COUNT(*) FROM public.customer
    UNION ALL
    SELECT 'offer', COUNT(*) FROM public.offer
    UNION ALL
    SELECT 'order_item', COUNT(*) FROM public.order_item
    UNION ALL
    SELECT 'order_status_history', COUNT(*) FROM public.order_status_history
    UNION ALL
    SELECT 'orders', COUNT(*) FROM public.orders
    UNION ALL
    SELECT 'payment', COUNT(*) FROM public.payment
    UNION ALL
    SELECT 'product', COUNT(*) FROM public.product
    UNION ALL
    SELECT 'product_skin_type', COUNT(*) FROM public.product_skin_type
    UNION ALL
    SELECT 'review', COUNT(*) FROM public.review
    UNION ALL
    SELECT 'seller', COUNT(*) FROM public.seller
    UNION ALL
    SELECT 'skin_type', COUNT(*) FROM public.skin_type
)
SELECT table_name, total
FROM table_counts
UNION ALL
SELECT 'TOTAL', SUM(total)
FROM table_counts;


-- 26. INSERT, UPDATE and DELETE demonstration
-- Test database only.
-- ROLLBACK prevents permanent row changes.

BEGIN;

INSERT INTO public.brand (name)
VALUES ('Temporary Demo Brand');

UPDATE public.brand
SET name = 'Updated Demo Brand'
WHERE name = 'Temporary Demo Brand';

DELETE FROM public.brand
WHERE name = 'Updated Demo Brand';

ROLLBACK;

-- END OF SQL QUERIES