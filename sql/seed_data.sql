-- Cosmetics Store Database
-- University Database Project
-- Synthetic Sample Data
-- 10 records per table (160 records)
-- Run only on a newly created, empty test database.

BEGIN;

-- 01. BRAND
INSERT INTO public.brand (name)
VALUES
('CeraVe'),
('Nivea'),
('Neutrogena'),
('Garnier'),
('The Ordinary'),
('Maybelline'),
('Dove'),
('Bioderma'),
('Eucerin'),
('La Roche-Posay');

-- 02. CATEGORY
INSERT INTO public.category (name)
VALUES
('Moisturizer'),
('Cleanser'),
('Sunscreen'),
('Serum'),
('Face Mask'),
('Lipstick'),
('Foundation'),
('Shampoo'),
('Toner'),
('Eye Cream');

-- 03. SKIN TYPE
INSERT INTO public.skin_type (name)
VALUES
('Normal'),
('Dry'),
('Oily'),
('Combination'),
('Sensitive'),
('Acne-prone'),
('Mature'),
('Dehydrated'),
('Very Dry'),
('All Skin Types');

-- 04. CUSTOMER
INSERT INTO public.customer
(full_name, email, password_hash, phone, telegram_id)
SELECT
    'Demo Customer ' || i,
    'customer' || i || '@example.com',
    'DISABLED_DEMO_ACCOUNT',
    NULL,
    NULL
FROM generate_series(1, 10) AS i;

-- 05. SELLER
INSERT INTO public.seller
(shop_name, email, password_hash)
SELECT
    'Demo Cosmetics Shop ' || i,
    'seller' || i || '@example.com',
    'DISABLED_DEMO_ACCOUNT'
FROM generate_series(1, 10) AS i;

-- 06. PRODUCT
INSERT INTO public.product
(brand_id, category_id, name, description)
VALUES
(1, 1, 'Daily Moisturizing Cream', 'Hydrating cream'),
(2, 2, 'Gentle Face Cleanser', 'Daily facial cleanser'),
(3, 3, 'SPF 50 Sunscreen', 'Sun protection'),
(4, 4, 'Vitamin C Serum', 'Brightening serum'),
(5, 5, 'Hydrating Face Mask', 'Moisturizing mask'),
(6, 6, 'Matte Lipstick', 'Matte lip color'),
(7, 7, 'Liquid Foundation', 'Light coverage'),
(8, 8, 'Gentle Shampoo', 'Daily hair care'),
(9, 9, 'Refreshing Toner', 'Facial toner'),
(10, 10, 'Hydrating Eye Cream', 'Eye care');

-- 07. PRODUCT SKIN TYPE
INSERT INTO public.product_skin_type
(product_id, skin_type_id)
SELECT i, i
FROM generate_series(1, 10) AS i;

-- 08. OFFER
INSERT INTO public.offer
(seller_id, product_id, price, stock, expiry_date)
SELECT
    i,
    i,
    100000 + i * 25000,
    50 + i,
    CURRENT_DATE + 730
FROM generate_series(1, 10) AS i;

-- 09. ADDRESS
INSERT INTO public.address
(customer_id, province, city, street, postal_code)
SELECT
    i,
    'Demo Province',
    'Demo City',
    'Sample Street ' || i,
    LPAD(i::text, 10, '0')
FROM generate_series(1, 10) AS i;

-- 10. CART
INSERT INTO public.cart (customer_id)
SELECT i
FROM generate_series(1, 10) AS i;

-- 11. CART ITEM
INSERT INTO public.cart_item
(cart_id, seller_id, product_id, quantity)
SELECT i, i, i, 2
FROM generate_series(1, 10) AS i;

-- 12. ORDERS
INSERT INTO public.orders
(customer_id, created_at)
SELECT
    i,
    CURRENT_TIMESTAMP
FROM generate_series(1, 10) AS i;

-- 13. ORDER ITEM
INSERT INTO public.order_item
(order_id, seller_id, product_id, quantity, unit_price)
SELECT
    i,
    i,
    i,
    2,
    100000 + i * 25000
FROM generate_series(1, 10) AS i;

-- 14. PAYMENT
INSERT INTO public.payment
(order_id, amount, paid_at, method)
SELECT
    i,
    2 * (100000 + i * 25000),
    CURRENT_TIMESTAMP,
    'simulation'
FROM generate_series(1, 10) AS i;

-- 15. ORDER STATUS HISTORY
INSERT INTO public.order_status_history
(order_id, status, changed_at)
SELECT
    i,
    'paid',
    CURRENT_TIMESTAMP
FROM generate_series(1, 10) AS i;

-- 16. REVIEW
INSERT INTO public.review
(order_item_id, rating, body, created_at)
SELECT
    i,
    (3 + i % 3)::smallint,
    'Sample product review ' || i,
    CURRENT_TIMESTAMP
FROM generate_series(1, 10) AS i;

COMMIT;