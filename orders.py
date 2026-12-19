from decimal import Decimal
from database import get_connection


class OrderError(Exception):
    pass


# ==============================
# Create Order
# ==============================

def create_order(customer_id):

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # 1. Find and lock customer cart

                cur.execute("""
                    SELECT cart_id
                    FROM public.cart
                    WHERE customer_id = %s
                    FOR UPDATE;
                """, (customer_id,))

                cart = cur.fetchone()

                if cart is None:
                    raise OrderError("سبد خرید شما خالی است.")

                cart_id = cart[0]

                # 2. Read cart items and lock offers

                cur.execute("""
                    SELECT
                        ci.seller_id,
                        ci.product_id,
                        ci.quantity,
                        o.price,
                        o.stock,
                        p.name,
                        o.expiry_date >= CURRENT_DATE
                    FROM public.cart_item ci
                    JOIN public.offer o
                        ON o.seller_id = ci.seller_id
                        AND o.product_id = ci.product_id
                    JOIN public.product p
                        ON p.product_id = ci.product_id
                    WHERE ci.cart_id = %s
                    ORDER BY ci.seller_id, ci.product_id
                    FOR UPDATE OF ci, o;
                """, (cart_id,))

                items = cur.fetchall()

                if not items:
                    raise OrderError("سبد خرید شما خالی است.")

                # 3. Validate products

                total_amount = Decimal("0")

                for item in items:

                    seller_id, product_id, quantity, price, stock, name, valid = item

                    if not valid:
                        raise OrderError(
                            f"تاریخ انقضای {name} گذشته است."
                        )

                    if quantity <= 0 or quantity > stock:
                        raise OrderError(
                            f"موجودی محصول {name} کافی نیست."
                        )

                    total_amount += price * quantity

                # 4. Create order

                cur.execute("""
                    INSERT INTO public.orders
                        (customer_id)
                    VALUES (%s)
                    RETURNING order_id;
                """, (customer_id,))

                order_id = cur.fetchone()[0]

                # 5. Insert order items

                for item in items:

                    seller_id, product_id, quantity, price, stock, name, valid = item

                    cur.execute("""
                        INSERT INTO public.order_item
                        (
                            order_id,
                            seller_id,
                            product_id,
                            quantity,
                            unit_price
                        )
                        VALUES (%s, %s, %s, %s, %s);
                    """, (
                        order_id,
                        seller_id,
                        product_id,
                        quantity,
                        price
                    ))

                    # 6. Reduce stock

                    cur.execute("""
                        UPDATE public.offer
                        SET stock = stock - %s
                        WHERE seller_id = %s
                        AND product_id = %s
                        AND stock >= %s;
                    """, (
                        quantity,
                        seller_id,
                        product_id,
                        quantity
                    ))

                    if cur.rowcount != 1:
                        raise OrderError(
                            "موجودی محصول تغییر کرده است."
                        )

                # 7. Register initial status

                cur.execute("""
                    INSERT INTO public.order_status_history
                        (order_id, status)
                    VALUES (%s, 'pending');
                """, (order_id,))

                # 8. Remove purchased cart items

                for item in items:

                    seller_id, product_id = item[:2]

                    cur.execute("""
                        DELETE FROM public.cart_item
                        WHERE cart_id = %s
                        AND seller_id = %s
                        AND product_id = %s;
                    """, (
                        cart_id,
                        seller_id,
                        product_id
                    ))

            conn.commit()

        return True, {
            "order_id": order_id,
            "total_amount": total_amount,
            "status": "pending"
        }

    except OrderError as exc:
        return False, str(exc)