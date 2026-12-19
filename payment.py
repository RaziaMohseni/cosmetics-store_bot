import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    return psycopg.connect(DATABASE_URL)


def pay_order(customer_id, order_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            # بررسی مالکیت سفارش
            cur.execute("""
                SELECT order_id
                FROM public.orders
                WHERE order_id = %s
                AND customer_id = %s
                FOR UPDATE;
            """, (order_id, customer_id))

            if not cur.fetchone():
                return False, "سفارش یافت نشد."

            # بررسی پرداخت تکراری
            cur.execute("""
                SELECT payment_id
                FROM public.payment
                WHERE order_id = %s;
            """, (order_id,))

            if cur.fetchone():
                return False, "برای این سفارش قبلاً رکورد پرداخت ثبت شده است."

            # بررسی آخرین وضعیت سفارش
            cur.execute("""
                SELECT status
                FROM public.order_status_history
                WHERE order_id = %s
                ORDER BY changed_at DESC, history_id DESC
                LIMIT 1;
            """, (order_id,))

            status = cur.fetchone()

            if not status or status[0] != "pending":
                return False, "این سفارش قابل پرداخت نیست."

            # محاسبه مبلغ سفارش
            cur.execute("""
                SELECT COALESCE(
                    SUM(quantity * unit_price), 0
                )
                FROM public.order_item
                WHERE order_id = %s;
            """, (order_id,))

            amount = cur.fetchone()[0]

            if amount <= 0:
                return False, "مبلغ سفارش نامعتبر است."

            # ثبت پرداخت آزمایشی
            cur.execute("""
                INSERT INTO public.payment
                    (order_id, amount, paid_at, method)
                VALUES (%s, %s, NOW(), %s)
                RETURNING payment_id;
            """, (order_id, amount, "simulation"))

            payment_id = cur.fetchone()[0]

            # ثبت وضعیت جدید سفارش
            cur.execute("""
                INSERT INTO public.order_status_history
                    (order_id, status)
                VALUES (%s, 'paid');
            """, (order_id,))

            conn.commit()

            return True, {
                "payment_id": payment_id,
                "order_id": order_id,
                "amount": amount,
                "status": "paid",
                "method": "simulation"
            }