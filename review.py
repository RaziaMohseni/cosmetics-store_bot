
from database import get_connection
from psycopg.rows import dict_row


# ==============================
# Get Reviewable Products
# ==============================

def get_reviewable_products(customer_id):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT
                    oi.order_item_id,
                    o.order_id,
                    p.product_id,
                    p.name AS product_name,
                    s.shop_name AS seller_name

                FROM public.order_item oi

                JOIN public.orders o
                    ON o.order_id = oi.order_id

                JOIN public.product p
                    ON p.product_id = oi.product_id

                JOIN public.seller s
                    ON s.seller_id = oi.seller_id

                WHERE o.customer_id = %s

                AND (
                    SELECT status
                    FROM public.order_status_history
                    WHERE order_id = o.order_id
                    ORDER BY changed_at DESC, history_id DESC
                    LIMIT 1
                ) = 'delivered'

                AND NOT EXISTS (
                    SELECT 1
                    FROM public.review r
                    WHERE r.order_item_id = oi.order_item_id
                )

                ORDER BY o.created_at DESC, oi.order_item_id DESC;
            """, (customer_id,))

            return cur.fetchall()


# ==============================
# Submit Review
# ==============================

def submit_review(customer_id, order_item_id, rating, body=None):

    if type(rating) is not int or not 1 <= rating <= 5:
        return False, "امتیاز باید بین ۱ تا ۵ باشد."

    if body is not None:
        body = body.strip()

        if len(body) > 1000:
            return False, "متن نظر نباید بیشتر از ۱۰۰۰ کاراکتر باشد."

        body = body or None

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO public.review
                    (order_item_id, rating, body)

                SELECT oi.order_item_id, %s, %s

                FROM public.order_item oi

                JOIN public.orders o
                    ON o.order_id = oi.order_id

                WHERE oi.order_item_id = %s
                AND o.customer_id = %s

                AND (
                    SELECT status
                    FROM public.order_status_history
                    WHERE order_id = o.order_id
                    ORDER BY changed_at DESC, history_id DESC
                    LIMIT 1
                ) = 'delivered'

                ON CONFLICT (order_item_id) DO NOTHING

                RETURNING review_id;

            """, (
                rating,
                body,
                order_item_id,
                customer_id
            ))

            result = cur.fetchone()

            if result is None:
                return False, "امکان ثبت نظر برای این خرید وجود ندارد یا قبلاً نظر ثبت شده است."

        conn.commit()

    return True, "نظر شما با موفقیت ثبت شد."


# ==============================
# Get Product Reviews
# ==============================

def get_product_reviews(product_id):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT
                    r.rating,
                    r.body,
                    r.created_at

                FROM public.review r

                JOIN public.order_item oi
                    ON oi.order_item_id = r.order_item_id

                WHERE oi.product_id = %s

                ORDER BY r.created_at DESC, r.review_id DESC;

            """, (product_id,))

            return cur.fetchall()


# ==============================
# Get Product Rating Summary
# ==============================

def get_product_rating(product_id):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT
                    COUNT(*) AS total_reviews,
                    ROUND(AVG(r.rating), 1) AS average_rating

                FROM public.review r

                JOIN public.order_item oi
                    ON oi.order_item_id = r.order_item_id

                WHERE oi.product_id = %s;

            """, (product_id,))

            return cur.fetchone()