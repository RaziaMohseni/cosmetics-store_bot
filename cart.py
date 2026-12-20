
from database import get_connection


# ==============================
# Get or Create Customer Cart
# ==============================

def get_or_create_cart(customer_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO public.cart (customer_id)
                VALUES (%s)
                ON CONFLICT (customer_id) DO NOTHING
                RETURNING cart_id;
            """, (customer_id,))

            cart = cur.fetchone()

            if cart is not None:
                return cart[0]

            cur.execute("""
                SELECT cart_id
                FROM public.cart
                WHERE customer_id = %s;
            """, (customer_id,))

            cart = cur.fetchone()

            return cart[0]


# ==============================
# Get Available Products
# ==============================

def get_available_products():

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    p.product_id,
                    p.name AS product_name,
                    s.seller_id,
                    s.shop_name,
                    o.price,
                    o.stock,
                    o.expiry_date
                FROM public.offer AS o
                JOIN public.product AS p
                    ON o.product_id = p.product_id
                JOIN public.seller AS s
                    ON o.seller_id = s.seller_id
                WHERE o.stock > 0
                  AND o.expiry_date >= CURRENT_DATE
                ORDER BY p.name, o.price;
            """)

            return cur.fetchall()


# ==============================
# Add Product to Cart
# ==============================

def add_to_cart(
    customer_id,
    seller_id,
    product_id,
    quantity=1
):

    if type(quantity) is not int or quantity <= 0:
        return False, "تعداد محصول باید عدد صحیح مثبت باشد."

    cart_id = get_or_create_cart(customer_id)

    with get_connection() as conn:
        with conn.cursor() as cur:

            # Lock and check customer cart
            cur.execute("""
                SELECT cart_id
                FROM public.cart
                WHERE cart_id = %s
                  AND customer_id = %s
                FOR UPDATE;
            """, (cart_id, customer_id))

            if cur.fetchone() is None:
                return False, "سبد خرید یافت نشد."

            # Check product availability
            cur.execute("""
                SELECT stock
                FROM public.offer
                WHERE seller_id = %s
                  AND product_id = %s
                  AND expiry_date >= CURRENT_DATE
                FOR UPDATE;
            """, (seller_id, product_id))

            offer = cur.fetchone()

            if offer is None:
                return False, "محصول قابل خرید نیست."

            stock = offer[0]

            # Check existing quantity
            cur.execute("""
                SELECT quantity
                FROM public.cart_item
                WHERE cart_id = %s
                  AND seller_id = %s
                  AND product_id = %s;
            """, (
                cart_id,
                seller_id,
                product_id
            ))

            item = cur.fetchone()

            current_quantity = item[0] if item else 0

            new_quantity = current_quantity + quantity

            if new_quantity > stock:
                return False, "موجودی محصول کافی نیست."

            # Insert or update cart item
            cur.execute("""
                INSERT INTO public.cart_item
                (
                    cart_id,
                    seller_id,
                    product_id,
                    quantity
                )
                VALUES (%s, %s, %s, %s)

                ON CONFLICT
                    (cart_id, seller_id, product_id)

                DO UPDATE SET
                    quantity = EXCLUDED.quantity;
            """, (
                cart_id,
                seller_id,
                product_id,
                new_quantity
            ))

    return True, "محصول با موفقیت به سبد خرید اضافه شد."
# ==============================
# Get Customer Cart
# ==============================

def get_cart_items(customer_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    p.product_id,
                    p.name,
                    s.seller_id,
                    s.shop_name,
                    ci.quantity,
                    o.price,
                    ci.quantity * o.price AS total_price
                FROM public.cart c

                JOIN public.cart_item ci
                    ON c.cart_id = ci.cart_id

                JOIN public.product p
                    ON ci.product_id = p.product_id

                JOIN public.seller s
                    ON ci.seller_id = s.seller_id

                JOIN public.offer o
                    ON ci.product_id = o.product_id
                    AND ci.seller_id = o.seller_id

                WHERE c.customer_id = %s

                ORDER BY p.name;
            """, (customer_id,))

            return cur.fetchall()
        # ==============================
# Calculate Cart Total
# ==============================

def get_cart_total(customer_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT COALESCE(
                    SUM(ci.quantity * o.price), 0
                )
                FROM public.cart c

                JOIN public.cart_item ci
                    ON c.cart_id = ci.cart_id

                JOIN public.offer o
                    ON ci.product_id = o.product_id
                    AND ci.seller_id = o.seller_id

                WHERE c.customer_id = %s;
            """, (customer_id,))

            return cur.fetchone()[0]
        # ==============================
# Update Cart Item Quantity
# ==============================

def update_cart_quantity(
    customer_id,
    seller_id,
    product_id,
    quantity
):

    if not isinstance(quantity, int) or quantity <= 0:
        return False, "تعداد باید عدد صحیح و بیشتر از صفر باشد."

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT stock
                FROM public.offer
                WHERE seller_id = %s
                AND product_id = %s
                AND expiry_date >= CURRENT_DATE
                FOR UPDATE;
            """, (seller_id, product_id))

            offer = cur.fetchone()

            if offer is None:
                return False, "محصول موجود نیست یا منقضی شده است."

            if quantity > offer[0]:
                return False, "موجودی محصول کافی نیست."

            cur.execute("""
                UPDATE public.cart_item ci
                SET quantity = %s
                FROM public.cart c
                WHERE ci.cart_id = c.cart_id
                AND c.customer_id = %s
                AND ci.seller_id = %s
                AND ci.product_id = %s
                RETURNING ci.quantity;
            """, (
                quantity,
                customer_id,
                seller_id,
                product_id
            ))

            if cur.fetchone() is None:
                return False, "محصول در سبد خرید یافت نشد."

    return True, "تعداد محصول با موفقیت تغییر کرد."
# ==============================
# Remove Cart Item
# ==============================

def remove_cart_item(
    customer_id,
    seller_id,
    product_id
):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                DELETE FROM public.cart_item ci
                USING public.cart c
                WHERE ci.cart_id = c.cart_id
                AND c.customer_id = %s
                AND ci.seller_id = %s
                AND ci.product_id = %s
                RETURNING ci.product_id;
            """, (
                customer_id,
                seller_id,
                product_id
            ))

            if cur.fetchone() is None:
                return False, "محصول در سبد خرید یافت نشد."

    return True, "محصول با موفقیت از سبد خرید حذف شد."
# ==============================
# Get Product Catalog
# ==============================

def get_product_catalog():

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    p.product_id,
                    p.name
                FROM public.product AS p
                WHERE EXISTS (
                    SELECT 1
                    FROM public.offer AS o
                    WHERE o.product_id = p.product_id
                      AND o.stock > 0
                      AND o.expiry_date >= CURRENT_DATE
                )
                ORDER BY p.name, p.product_id;
            """)

            return cur.fetchall()
# ==============================
# Get Product Details
# ==============================

def get_product_details(product_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    p.product_id,
                    p.name,
                    p.description,
                    b.name AS brand_name,
                    c.name AS category_name
                FROM public.product AS p
                JOIN public.brand AS b
                    ON p.brand_id = b.brand_id
                JOIN public.category AS c
                    ON p.category_id = c.category_id
                WHERE p.product_id = %s;
            """, (product_id,))

            return cur.fetchone()
