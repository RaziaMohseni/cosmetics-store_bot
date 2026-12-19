
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from psycopg.errors import UniqueViolation
from database import get_connection


# ==============================
# Password Hashing
# ==============================

def hash_password(password):
    return generate_password_hash(
        password,
        method="scrypt"
    )


def verify_password(password_hash, password):

    if not password_hash.startswith("scrypt:"):
        return False

    try:
        return check_password_hash(
            password_hash,
            password
        )

    except (ValueError, TypeError):
        return False


# ==============================
# Customer Login
# ==============================

def authenticate_customer(email, password):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT customer_id,
                       full_name,
                       email,
                       password_hash
                FROM public.customer
                WHERE lower(email) = lower(%s);
            """, (email.strip(),))

            customers = cur.fetchmany(2)

    if len(customers) != 1:
        return None

    customer = customers[0]

    if not verify_password(customer[3], password):
        return None

    return {
        "customer_id": customer[0],
        "full_name": customer[1],
        "email": customer[2]
    }


# ==============================
# Customer Registration
# ==============================

def register_customer(full_name, email, password, phone=None):

    full_name = full_name.strip()
    email = email.strip().lower()
    phone = phone.strip() if phone else None

    if not full_name:
        return False, "نام و نام خانوادگی را وارد کنید."

    if email.count("@") != 1 or "." not in email.split("@")[-1]:
        return False, "ایمیل معتبر نیست."

    if len(password) < 8:
        return False, "رمز عبور باید حداقل ۸ کاراکتر باشد."

    password_hash = hash_password(password)

    try:

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT 1
                    FROM public.customer
                    WHERE lower(email) = lower(%s);
                """, (email,))

                if cur.fetchone():
                    return False, "این ایمیل قبلاً ثبت شده است."

                cur.execute("""
                    INSERT INTO public.customer
                    (
                        full_name,
                        email,
                        password_hash,
                        phone
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING customer_id;
                """, (
                    full_name,
                    email,
                    password_hash,
                    phone
                ))

                customer_id = cur.fetchone()[0]

        return True, customer_id

    except UniqueViolation:
        return False, "این ایمیل قبلاً ثبت شده است."


# ==============================
# Link Telegram Account
# ==============================

def link_telegram_account(customer_id, telegram_id):

    try:

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    UPDATE public.customer
                    SET telegram_id = %s
                    WHERE customer_id = %s
                    AND (
                        telegram_id IS NULL
                        OR telegram_id = %s
                    )
                    RETURNING customer_id;
                """, (
                    telegram_id,
                    customer_id,
                    telegram_id
                ))

                result = cur.fetchone()

                if result is None:
                    return False, (
                        "این حساب به تلگرام دیگری متصل است "
                        "یا مشتری وجود ندارد."
                    )

        return True, "حساب تلگرام با موفقیت متصل شد."

    except UniqueViolation:

        return False, (
            "این شناسه تلگرام قبلاً به حساب دیگری متصل شده است."
        )


# ==============================
# Find Customer by Telegram ID
# ==============================

def get_customer_by_telegram(telegram_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    customer_id,
                    full_name,
                    email,
                    phone
                FROM public.customer
                WHERE telegram_id = %s;
            """, (telegram_id,))

            customer = cur.fetchone()

    if customer is None:
        return None

    return {
        "customer_id": customer[0],
        "full_name": customer[1],
        "email": customer[2],
        "phone": customer[3]
    }
# ==============================
# Logout Telegram Account
# ==============================

def logout_customer(telegram_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                UPDATE public.customer
                SET telegram_id = NULL
                WHERE telegram_id = %s
                RETURNING customer_id;
            """, (telegram_id,))

            result = cur.fetchone()

    if result is None:
        return False, "شما وارد حساب کاربری نشده‌اید."

    return True, "با موفقیت از حساب کاربری خارج شدید."