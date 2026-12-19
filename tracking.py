import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_customer_orders(customer_id):
    with psycopg.connect(
        DATABASE_URL, row_factory=dict_row
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    o.order_id,
                    o.created_at,
                    COALESCE(
                        (
                            SELECT SUM(quantity * unit_price)
                            FROM public.order_item
                            WHERE order_id = o.order_id
                        ), 0
                    ) AS total_amount,
                    COALESCE(
                        (
                            SELECT status
                            FROM public.order_status_history
                            WHERE order_id = o.order_id
                            ORDER BY changed_at DESC, history_id DESC
                            LIMIT 1
                        ), 'pending'
                    ) AS status,
                    p.payment_id,
                    p.paid_at
                FROM public.orders AS o
                LEFT JOIN public.payment AS p
                    ON p.order_id = o.order_id
                WHERE o.customer_id = %s
                ORDER BY o.created_at DESC, o.order_id DESC;
            """, (customer_id,))

            return cur.fetchall()


def get_order_details(customer_id, order_id):
    with psycopg.connect(
        DATABASE_URL, row_factory=dict_row
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT order_id, created_at
                FROM public.orders
                WHERE customer_id = %s
                AND order_id = %s;
            """, (customer_id, order_id))

            order = cur.fetchone()

            if not order:
                return None

            cur.execute("""
                SELECT
                    p.name AS product_name,
                    s.shop_name AS seller_name,
                    oi.quantity,
                    oi.unit_price,
                    oi.quantity * oi.unit_price AS subtotal
                FROM public.order_item AS oi
                JOIN public.product AS p
                    ON p.product_id = oi.product_id
                JOIN public.seller AS s
                    ON s.seller_id = oi.seller_id
                WHERE oi.order_id = %s;
            """, (order_id,))

            order["items"] = cur.fetchall()

            cur.execute("""
                SELECT status, changed_at
                FROM public.order_status_history
                WHERE order_id = %s
                ORDER BY changed_at, history_id;
            """, (order_id,))

            order["history"] = cur.fetchall()

            cur.execute("""
                SELECT payment_id, amount, method, paid_at
                FROM public.payment
                WHERE order_id = %s;
            """, (order_id,))

            order["payment"] = cur.fetchone()

            order["total_amount"] = sum(
                item["subtotal"] for item in order["items"]
            )

            return order