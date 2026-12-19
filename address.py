import os
import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


# =====================================
# Database Connection
# =====================================

def get_connection():
    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


# =====================================
# Address Validation
# =====================================

def validate_address(province, city, street, postal_code):

    province = province.strip()
    city = city.strip()
    street = street.strip()
    postal_code = postal_code.strip()

    if not all([province, city, street, postal_code]):
        return False, "تمام فیلدهای آدرس الزامی هستند."

    if len(province) > 50:
        return False, "نام استان بیش از حد طولانی است."

    if len(city) > 50:
        return False, "نام شهر بیش از حد طولانی است."

    if len(street) > 255:
        return False, "نشانی بیش از حد طولانی است."

    if len(postal_code) != 10 or not postal_code.isdecimal():
        return False, "کد پستی باید ۱۰ رقم باشد."

    postal_code = "".join(str(int(c)) for c in postal_code)

    return True, (province, city, street, postal_code)


# =====================================
# Add Address
# =====================================

def add_address(customer_id, province, city, street, postal_code):

    valid, result = validate_address(
        province, city, street, postal_code
    )

    if not valid:
        return False, result

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO public.address
                    (customer_id, province, city, street, postal_code)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING address_id;
                """,
                (customer_id, *result)
            )

            address = cur.fetchone()

    return True, address


# =====================================
# Get Customer Addresses
# =====================================

def get_customer_addresses(customer_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT
                    address_id,
                    province,
                    city,
                    street,
                    postal_code
                FROM public.address
                WHERE customer_id = %s
                ORDER BY address_id DESC;
                """,
                (customer_id,)
            )

            return cur.fetchall()


# =====================================
# Update Address
# =====================================

def update_address(
    customer_id,
    address_id,
    province,
    city,
    street,
    postal_code
):

    valid, result = validate_address(
        province, city, street, postal_code
    )

    if not valid:
        return False, result

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                UPDATE public.address
                SET
                    province = %s,
                    city = %s,
                    street = %s,
                    postal_code = %s
                WHERE address_id = %s
                  AND customer_id = %s
                RETURNING address_id;
                """,
                (*result, address_id, customer_id)
            )

            address = cur.fetchone()

    if not address:
        return False, "آدرس مورد نظر یافت نشد."

    return True, "آدرس با موفقیت ویرایش شد."


# =====================================
# Delete Address
# =====================================

def delete_address(customer_id, address_id):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                DELETE FROM public.address
                WHERE address_id = %s
                  AND customer_id = %s
                RETURNING address_id;
                """,
                (address_id, customer_id)
            )

            address = cur.fetchone()

    if not address:
        return False, "آدرس مورد نظر یافت نشد."

    return True, "آدرس با موفقیت حذف شد."