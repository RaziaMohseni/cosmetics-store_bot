
import os
import logging
import telebot
import psycopg
from address import (
    add_address,
    get_customer_addresses,
    update_address,
    delete_address
)
from tracking import get_customer_orders, get_order_details
from payment import pay_order
from orders import create_order
from review import (
    get_reviewable_products,
    submit_review,
    get_product_reviews,
    get_product_rating
)


from cart import (
    get_or_create_cart,
    get_available_products,
    get_product_catalog,
    get_product_details,
    add_to_cart,
    get_cart_items,
    get_cart_total,
    update_cart_quantity,
    remove_cart_item
)


from dotenv import load_dotenv
from telebot import types

from auth import (
    get_customer_by_telegram,
    logout_customer
)

from auth_token import (
    create_token,
    revoke_user_tokens
)

from account_link import (
    create_link_request,
    confirm_link_request,
    cancel_link_request,
    revoke_user_link_requests
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")

if not BOT_TOKEN or not DATABASE_URL:
    raise RuntimeError(
        "BOT_TOKEN or DATABASE_URL is missing."
    )

logging.basicConfig(level=logging.INFO)

from step_backend import PostgresHandlerBackend

bot = telebot.TeleBot(
    BOT_TOKEN,
    threaded=False,
    next_step_backend=PostgresHandlerBackend()
)


# ==============================
# Database Connection
# ==============================

def get_connection():
    return psycopg.connect(DATABASE_URL)


def fetch_data(query, params=None):

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(query, params)

            return cur.fetchall()


# ==============================
# Send Results
# ==============================

def send_results(message, title, rows):

    if not rows:
        bot.send_message(
            message.chat.id,
            "موردی یافت نشد."
        )
        return

    result = title + "\n\n"

    for i, row in enumerate(rows, 1):

        line = f"{i}. {row[0]}\n"

        if len(result) + len(line) > 3500:

            bot.send_message(
                message.chat.id,
                result
            )

            result = ""

        result += line

    if result:

        bot.send_message(
            message.chat.id,
            result
        )


def show_list(message, title, query, params=None):

    try:

        rows = fetch_data(query, params)

        send_results(message, title, rows)

    except Exception:

        logging.exception("Database query failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت اطلاعات."
        )


# ==============================
# Private Chat Check
# ==============================

def private_chat_required(message):

    if message.chat.type != "private":

        bot.reply_to(
            message,
            "لطفاً در گفت‌وگوی خصوصی ربات اقدام کنید."
        )

        return False

    return True


# ==============================
# Dynamic Main Menu
# ==============================

def show_main_menu(chat_id, telegram_id):

    try:
        customer = get_customer_by_telegram(
            telegram_id
        )

    except Exception:
        logging.exception("Customer lookup failed")

        bot.send_message(
            chat_id,
            "❌ خطا در دریافت اطلاعات حساب."
        )

        return

    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    if customer:

        markup.add(
            "👤 حساب کاربری",
            "🚪 خروج از حساب"
        )

        markup.add(
            "⭐ ثبت نظر و امتیاز"
        )

        welcome = (
            f"🌸 {customer['full_name']} عزیز، "
            "خوش آمدید!\n\n"
            "✅ شما وارد حساب کاربری خود شده‌اید."
        )

    else:

        markup.add(
            "🔐 ورود",
            "📝 ثبت‌نام"
        )

        welcome = (
            "🌸 به فروشگاه لوازم آرایشی خوش آمدید!"
        )

    markup.add(
        "🛍 محصولات",
        "📂 دسته‌بندی‌ها",
        "🔍 جستجوی محصول",
        "🏷 برندها",
        "🧴 نوع پوست",
        "🛒 سبد خرید",
        "📦 پیگیری سفارش",
        "📍 مدیریت آدرس‌ها",
        "☎️ پشتیبانی"
    )

    bot.send_message(
        chat_id,
        welcome +
        "\n\nلطفاً یکی از گزینه‌های زیر را انتخاب کنید.",
        reply_markup=markup
    )


@bot.message_handler(commands=["start", "menu"])
def start(message):

    if not private_chat_required(message):
        return

    show_main_menu(
        message.chat.id,
        message.from_user.id
    )


# ==============================
# Customer Profile
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "👤 حساب کاربری"
)
def show_profile(message):

    if not private_chat_required(message):
        return

    try:

        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if not customer:

            bot.send_message(
                message.chat.id,
                "🔐 ابتدا وارد حساب کاربری خود شوید."
            )

            return

        phone = (
            customer["phone"]
            or "ثبت نشده"
        )

        result = (
            "👤 اطلاعات حساب کاربری\n\n"
            f"🆔 شماره مشتری: {customer['customer_id']}\n"
            f"👤 نام: {customer['full_name']}\n"
            f"📧 ایمیل: {customer['email']}\n"
            f"📱 شماره تماس: {phone}\n\n"
            "✅ وضعیت: متصل به تلگرام"
        )

        bot.send_message(
            message.chat.id,
            result
        )

    except Exception:

        logging.exception("Profile lookup failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت اطلاعات حساب."
        )


# ==============================
# Logout Request
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "🚪 خروج از حساب"
)
def request_logout(message):

    if not private_chat_required(message):
        return

    try:

        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if not customer:

            bot.send_message(
                message.chat.id,
                "شما وارد حساب کاربری نشده‌اید."
            )

            start(message)

            return

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "✅ تأیید خروج",
                callback_data=(
                    f"logout_confirm:{customer['customer_id']}"
                )
            ),
            types.InlineKeyboardButton(
                "❌ انصراف",
                callback_data="logout_cancel"
            )
        )

        bot.send_message(
            message.chat.id,
            "🚪 آیا از خروج از حساب خود مطمئن هستید؟",
            reply_markup=markup
        )

    except Exception:

        logging.exception("Logout request failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت اطلاعات حساب."
        )


# ==============================
# Logout Confirmation
# ==============================

@bot.callback_query_handler(
    func=lambda call: bool(call.data) and (
        call.data.startswith("logout_confirm:")
        or call.data == "logout_cancel"
    )
)
def handle_logout(call):

    telegram_id = call.from_user.id

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != telegram_id
    ):

        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )

        return

    if call.data == "logout_cancel":

        bot.answer_callback_query(
            call.id,
            "خروج لغو شد."
        )

        bot.edit_message_text(
            "❌ خروج از حساب لغو شد.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )

        return

    try:

        customer = get_customer_by_telegram(
            telegram_id
        )

        expected_id = call.data.split(":", 1)[1]

        if (
            not customer
            or str(customer["customer_id"]) != expected_id
        ):

            bot.answer_callback_query(
                call.id,
                "درخواست خروج دیگر معتبر نیست.",
                show_alert=True
            )

            return

        revoke_user_tokens(telegram_id)

        revoke_user_link_requests(telegram_id)

        logout_customer(telegram_id)

        if get_customer_by_telegram(telegram_id):

            raise RuntimeError(
                "Customer is still linked."
            )

    except Exception:

        logging.exception("Logout failed")

        bot.answer_callback_query(
            call.id,
            "❌ خطا در خروج از حساب.",
            show_alert=True
        )

        return

    bot.answer_callback_query(
        call.id,
        "با موفقیت خارج شدید."
    )

    bot.edit_message_text(
        "✅ شما با موفقیت از حساب خارج شدید.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    show_main_menu(
        call.message.chat.id,
        telegram_id
    )


# ==============================
# Products
# ==============================

# ==============================
# Product Catalog List
# ==============================

def show_product_catalog(chat_id, page=0, message_id=None):

    products = get_product_catalog()

    if not products:
        bot.send_message(
            chat_id,
            "در حال حاضر محصول قابل خرید وجود ندارد."
        )
        return

    page_size = 10
    total_pages = (len(products) + page_size - 1) // page_size

    page = max(0, min(page, total_pages - 1))

    start_index = page * page_size
    end_index = start_index + page_size

    markup = types.InlineKeyboardMarkup(row_width=1)

    for product_id, name in products[start_index:end_index]:

        markup.add(
            types.InlineKeyboardButton(
                name,
                callback_data=f"product_detail:{product_id}"
            )
        )

    nav = []

    if page > 0:
        nav.append(
            types.InlineKeyboardButton(
                "◀️ قبلی",
                callback_data=f"product_list:{page - 1}"
            )
        )

    if page + 1 < total_pages:
        nav.append(
            types.InlineKeyboardButton(
                "بعدی ▶️",
                callback_data=f"product_list:{page + 1}"
            )
        )

    if nav:
        markup.row(*nav)

    text = (
        "🛍 فهرست محصولات فروشگاه\n\n"
        f"📦 تعداد محصولات: {len(products)}\n"
        f"📄 صفحه {page + 1} از {total_pages}\n\n"
        "لطفاً محصول موردنظر خود را انتخاب کنید."
    )

    if message_id is None:
        bot.send_message(
            chat_id,
            text,
            reply_markup=markup
        )
    else:
        bot.edit_message_text(
            text,
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=markup
        )



# ==============================
# Show Product Details
# ==============================

@bot.callback_query_handler(
    func=lambda c: bool(c.data)
    and c.data.startswith("product_detail:")
)
def handle_product_detail(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )
        return

    try:
        product_id = int(call.data.split(":")[1])

        product = get_product_details(product_id)

        if not product:
            bot.answer_callback_query(
                call.id,
                "محصول یافت نشد.",
                show_alert=True
            )
            return

        _, name, description, brand, category = product

        skin_types = fetch_data("""
            SELECT st.name
            FROM public.skin_type AS st
            JOIN public.product_skin_type AS pst
                ON st.skin_type_id = pst.skin_type_id
            WHERE pst.product_id = %s
            ORDER BY st.name;
        """, (product_id,))

        skin_text = (
            "، ".join(row[0] for row in skin_types)
            if skin_types
            else "مشخص نشده"
        )

        rating = get_product_rating(product_id)

        total_reviews = rating["total_reviews"]
        average_rating = rating["average_rating"]

        rating_text = (
            f"{average_rating:.1f} از 5"
            if total_reviews > 0
            else "هنوز نظری ثبت نشده است."
        )

        text = (
            f"🛍 {name}\n\n"
            f"🏷 برند: {brand}\n"
            f"📂 دسته‌بندی: {category}\n"
            f"🧴 نوع پوست: {skin_text}\n\n"
            f"📝 توضیحات:\n"
            f"{(description or 'ثبت نشده')[:2000]}\n\n"
            f"⭐ امتیاز: {rating_text}\n"
            f"💬 تعداد نظرات: {total_reviews}"
        )

        markup = types.InlineKeyboardMarkup(
            row_width=1
        )

        markup.add(
            types.InlineKeyboardButton(
                "🏪 مشاهده فروشندگان",
                callback_data=f"product_sellers:{product_id}"
            )
        )

        if total_reviews > 0:
            markup.add(
                types.InlineKeyboardButton(
                    "💬 مشاهده نظرات",
                    callback_data=f"product_reviews:{product_id}"
                )
            )

        markup.add(
            types.InlineKeyboardButton(
                "🔙 بازگشت به فهرست محصولات",
                callback_data="product_list:0"
            )
        )

        bot.answer_callback_query(call.id)

        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=markup
        )

    except Exception:
        logging.exception("Product details failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت مشخصات محصول."
        )


# ==============================
# Product Sellers
# ==============================

@bot.callback_query_handler(
    func=lambda c: bool(c.data)
    and c.data.startswith("product_sellers:")
)
def handle_product_sellers(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )
        return

    try:
        product_id = int(call.data.split(":")[1])

        offers = [
            row for row in get_available_products()
            if row[0] == product_id
        ]

        if not offers:
            bot.answer_callback_query(
                call.id,
                "این محصول در حال حاضر موجود نیست.",
                show_alert=True
            )
            return

        offers.sort(key=lambda row: row[4])

        bot.answer_callback_query(call.id)

        bot.send_message(
            call.message.chat.id,
            f"🏪 فروشندگان {offers[0][1]}\n\n"
            f"تعداد فروشندگان: {len(offers)}\n"
            "مرتب‌شده از کمترین به بیشترین قیمت."
        )

        for offer in offers:

            pid, name, seller_id, shop, price, stock, expiry = offer

            markup = types.InlineKeyboardMarkup()

            markup.add(
                types.InlineKeyboardButton(
                    "🛒 خرید از این فروشنده",
                    callback_data=f"buy:{seller_id}:{pid}"
                )
            )

            text = (
                f"🏪 فروشنده: {shop}\n"
                f"💰 قیمت: {price:,.2f}\n"
                f"📦 موجودی: {stock}\n"
                f"📅 تاریخ انقضا: {expiry}"
            )

            bot.send_message(
                call.message.chat.id,
                text,
                reply_markup=markup
            )

    except Exception:
        logging.exception("Product sellers failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت فروشندگان."
        )




# ==============================
# Product Filters
# ==============================

@bot.callback_query_handler(
    func=lambda c: bool(c.data)
    and c.data.startswith((
        "filter_category:",
        "filter_brand:",
        "filter_skin:"
    ))
)
def handle_product_filter(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )
        return

    try:

        filter_type, filter_id = call.data.split(":")
        filter_id = int(filter_id)

        conditions = {
            "filter_category": "p.category_id = %s",
            "filter_brand": "p.brand_id = %s",
            "filter_skin": """
                EXISTS (
                    SELECT 1
                    FROM public.product_skin_type AS pst
                    WHERE pst.product_id = p.product_id
                    AND pst.skin_type_id = %s
                )
            """
        }

        condition = conditions[filter_type]

        products = fetch_data(f"""
            SELECT p.product_id, p.name
            FROM public.product AS p
            WHERE {condition}
            AND EXISTS (
                SELECT 1
                FROM public.offer AS o
                WHERE o.product_id = p.product_id
                AND o.stock > 0
                AND o.expiry_date >= CURRENT_DATE
            )
            ORDER BY p.name, p.product_id;
        """, (filter_id,))

        bot.answer_callback_query(call.id)

        if not products:
            bot.send_message(
                call.message.chat.id,
                "محصول قابل خریدی برای این گزینه یافت نشد."
            )
            return

        bot.send_message(
            call.message.chat.id,
            f"📦 تعداد محصولات: {len(products)}"
        )

        for offset in range(0, len(products), 10):

            markup = types.InlineKeyboardMarkup(
                row_width=1
            )

            for product_id, name in products[offset:offset + 10]:

                markup.add(
                    types.InlineKeyboardButton(
                        name,
                        callback_data=f"product_detail:{product_id}"
                    )
                )

            bot.send_message(
                call.message.chat.id,
                "محصول موردنظر را انتخاب کنید:",
                reply_markup=markup
            )

    except Exception:

        logging.exception("Product filter failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در فیلتر محصولات."
        )



def product_page(chat_id, index=0, message_id=None):
    rows = get_available_products()

    if not rows:
        text = "در حال حاضر محصول قابل خرید وجود ندارد."
        markup = None

    else:
        index = max(0, min(index, len(rows) - 1))

        product_id, name, seller_id, shop, price, stock, expiry = rows[index]

        rating_info = get_product_rating(product_id)

        total_reviews = rating_info["total_reviews"]
        average_rating = rating_info["average_rating"]

        if total_reviews > 0:
            rating_text = (
                f"⭐ امتیاز محصول: {average_rating:.1f} از 5\n"
                f"💬 تعداد نظرات: {total_reviews}"
            )
        else:
            rating_text = "⭐ هنوز نظری ثبت نشده است."

        text = (
            f"🛍 {name}\n\n"
            f"🏪 فروشنده: {shop}\n"
            f"💰 قیمت: {price:,.2f}\n"
            f"📦 موجودی: {stock}\n"
            f"📅 تاریخ انقضا: {expiry}\n\n"
            f"{rating_text}\n\n"
            f"پیشنهاد {index + 1} از {len(rows)}"
        )

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "🛒 افزودن به سبد خرید",
                callback_data=f"buy:{seller_id}:{product_id}"
            )
        )

        if total_reviews > 0:
            markup.add(
                types.InlineKeyboardButton(
                    "💬 مشاهده نظرات",
                    callback_data=f"product_reviews:{product_id}"
                )
            )

        nav = []

        if index > 0:
            nav.append(
                types.InlineKeyboardButton(
                    "◀️ قبلی",
                    callback_data=f"catalog:{index-1}"
                )
            )

        if index + 1 < len(rows):
            nav.append(
                types.InlineKeyboardButton(
                    "بعدی ▶️",
                    callback_data=f"catalog:{index+1}"
                )
            )

        if nav:
            markup.row(*nav)

    if message_id is None:
        bot.send_message(
            chat_id,
            text,
            reply_markup=markup
        )
    else:
        bot.edit_message_text(
            text,
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=markup
        )



@bot.callback_query_handler(
    func=lambda c: bool(c.data)
    and c.data.startswith("product_reviews:")
)
def show_product_reviews(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )
        return

    bot.answer_callback_query(call.id)

    try:
        product_id = int(call.data.split(":")[1])

        reviews = get_product_reviews(product_id)

        if not reviews:
            bot.send_message(
                call.message.chat.id,
                "هنوز نظری برای این محصول ثبت نشده است."
            )
            return

        bot.send_message(
            call.message.chat.id,
            "💬 آخرین نظرات مشتریان:"
        )

        for review in reviews[:5]:

            stars = "⭐" * int(review["rating"])

            body = review["body"] or "بدون متن"

            date = review["created_at"].strftime(
                "%Y-%m-%d"
            )

            text = (
                f"{stars}\n\n"
                f"📝 نظر مشتری:\n{body[:3000]}\n\n"
                f"📅 تاریخ: {date}"
            )

            bot.send_message(
                call.message.chat.id,
                text,
                parse_mode=None
            )

    except Exception:
        logging.exception("Product reviews failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت نظرات محصول."
        )

# ==============================
# Products Menu Handler
# ==============================

@bot.message_handler(func=lambda m: m.text == "🛍 محصولات")
def show_products(message):

    if not private_chat_required(message):
        return

    try:
        show_product_catalog(message.chat.id)

    except Exception:
        logging.exception("Catalog failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت محصولات."
        )


# ==============================
# Product Catalog Navigation
# ==============================

@bot.callback_query_handler(
    func=lambda c: bool(c.data)
    and c.data.startswith("product_list:")
)
def handle_product_list(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )
        return

    try:
        page = int(call.data.split(":")[1])

        bot.answer_callback_query(call.id)

        show_product_catalog(
            call.message.chat.id,
            page,
            call.message.message_id
        )

    except Exception:
        logging.exception("Product navigation failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در نمایش فهرست محصولات."
        )



@bot.callback_query_handler(func=lambda c: bool(c.data) and c.data.startswith(("catalog:", "buy:", "qty:")))
def handle_catalog(call):
    if not call.message or call.message.chat.type != "private" or call.message.chat.id != call.from_user.id:
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
        return
    chat_id = call.message.chat.id
    try:
        parts = call.data.split(":")
        if parts[0] == "catalog":
            bot.answer_callback_query(call.id)
            product_page(chat_id, int(parts[1]), call.message.message_id)
            return
        customer = get_customer_by_telegram(call.from_user.id)
        if not customer:
            bot.answer_callback_query(call.id, "ابتدا وارد حساب کاربری شوید.", show_alert=True)
            return
        seller_id, product_id = map(int, parts[1:3])
        offer = next((r for r in get_available_products() if r[0] == product_id and r[2] == seller_id), None)
        if offer is None:
            bot.answer_callback_query(call.id, "این محصول دیگر قابل خرید نیست.", show_alert=True)
            return
        if parts[0] == "buy":
            markup = types.InlineKeyboardMarkup(row_width=3)
            markup.add(*[types.InlineKeyboardButton(str(q), callback_data=f"qty:{seller_id}:{product_id}:{customer['customer_id']}:{q}") for q in range(1, min(int(offer[5]), 5)+1)])
            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, f"تعداد موردنظر برای {offer[1]} را انتخاب کنید:", reply_markup=markup)
            return
        expected_id, quantity = map(int, parts[3:5])
        if expected_id != customer['customer_id'] or not 1 <= quantity <= min(int(offer[5]), 5):
            bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
            return
        # Remove the quantity keyboard before writing to reduce repeated submissions.
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=None)
        success, result = add_to_cart(customer['customer_id'], seller_id, product_id, quantity)
        bot.answer_callback_query(call.id, str(result)[:190], show_alert=True)
        bot.send_message(chat_id, ("✅ " if success else "❌ ") + str(result))
    except Exception:
        logging.exception("Catalog action failed")
        try:
            bot.answer_callback_query(call.id, "خطا در انجام درخواست.", show_alert=True)
        except Exception:
            pass


# ==============================
# Categories
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "📂 دسته‌بندی‌ها"
)
def show_categories(message):

    if not private_chat_required(message):
        return

    try:
        categories = fetch_data("""
            SELECT category_id, name
            FROM public.category
            ORDER BY name;
        """)

        if not categories:
            bot.send_message(
                message.chat.id,
                "دسته‌بندی یافت نشد."
            )
            return

        markup = types.InlineKeyboardMarkup(
            row_width=2
        )

        for category_id, name in categories:

            markup.add(
                types.InlineKeyboardButton(
                    name,
                    callback_data=f"filter_category:{category_id}"
                )
            )

        bot.send_message(
            message.chat.id,
            "📂 دسته‌بندی موردنظر را انتخاب کنید:",
            reply_markup=markup
        )

    except Exception:
        logging.exception("Categories failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت دسته‌بندی‌ها."
        )



# ==============================
# Brands
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "🏷 برندها"
)
def show_brands(message):

    if not private_chat_required(message):
        return

    try:
        brands = fetch_data("""
            SELECT brand_id, name
            FROM public.brand
            ORDER BY name;
        """)

        if not brands:
            bot.send_message(
                message.chat.id,
                "برندی یافت نشد."
            )
            return

        markup = types.InlineKeyboardMarkup(
            row_width=2
        )

        for brand_id, name in brands:

            markup.add(
                types.InlineKeyboardButton(
                    name,
                    callback_data=f"filter_brand:{brand_id}"
                )
            )

        bot.send_message(
            message.chat.id,
            "🏷 برند موردنظر را انتخاب کنید:",
            reply_markup=markup
        )

    except Exception:
        logging.exception("Brands failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت برندها."
        )



# ==============================
# Skin Types
# ==============================


@bot.message_handler(
    func=lambda m: m.text == "🧴 نوع پوست"
)
def show_skin_types(message):

    if not private_chat_required(message):
        return

    try:
        skin_types = fetch_data("""
            SELECT skin_type_id, name
            FROM public.skin_type
            ORDER BY name;
        """)

        if not skin_types:
            bot.send_message(
                message.chat.id,
                "نوع پوستی یافت نشد."
            )
            return

        markup = types.InlineKeyboardMarkup(
            row_width=2
        )

        for skin_type_id, name in skin_types:

            markup.add(
                types.InlineKeyboardButton(
                    name,
                    callback_data=f"filter_skin:{skin_type_id}"
                )
            )

        bot.send_message(
            message.chat.id,
            "🧴 نوع پوست خود را انتخاب کنید:",
            reply_markup=markup
        )

    except Exception:
        logging.exception("Skin types failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت انواع پوست."
        )



# ==============================
# Search Products
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "🔍 جستجوی محصول"
)
def search_product(message):

    if not private_chat_required(message):
        return

    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.add("❌ لغو جستجو")

    msg = bot.send_message(
        message.chat.id,
        "🔍 نام محصول موردنظر را وارد کنید:",
        reply_markup=markup
    )

    bot.register_next_step_handler(
        msg,
        search_result
    )



def search_result(message):

    if not private_chat_required(message):
        return

    if not message.text:
        start(message)
        return

    if message.text in [
        "❌ لغو جست‌وجو",
        "/start",
        "/menu",
        "/cancel"
    ]:
        start(message)
        return

    keyword = message.text.strip()

    if not keyword:
        start(message)
        return

    try:

        products = get_product_catalog()

        results = [
            (product_id, name)
            for product_id, name in products
            if keyword.casefold() in name.casefold()
        ]

        if not results:

            bot.send_message(
                message.chat.id,
                "🔍 محصولی با این نام یافت نشد."
            )

            start(message)
            return

        bot.send_message(
            message.chat.id,
            f"🔍 تعداد نتایج جستجو: {len(results)}"
        )

        for offset in range(0, len(results), 10):

            markup = types.InlineKeyboardMarkup(
                row_width=1
            )

            for product_id, name in results[offset:offset + 10]:

                markup.add(
                    types.InlineKeyboardButton(
                        name,
                        callback_data=f"product_detail:{product_id}"
                    )
                )

            bot.send_message(
                message.chat.id,
                "محصول موردنظر را انتخاب کنید:",
                reply_markup=markup
            )

        start(message)

    except Exception:

        logging.exception("Product search failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در جست‌وجوی محصولات."
        )

        start(message)



# ==============================
# Shopping Cart
# ==============================

def cart_controls(customer_id, item):
    product_id, _, seller_id, _, quantity, _, _ = item
    prefix = f"cart:{customer_id}:{seller_id}:{product_id}:{quantity}"
    markup = types.InlineKeyboardMarkup()
    buttons = []
    if quantity > 1:
        buttons.append(types.InlineKeyboardButton("➖ کاهش", callback_data=prefix + ":minus"))
    buttons.append(types.InlineKeyboardButton("➕ افزایش", callback_data=prefix + ":plus"))
    markup.row(*buttons)
    markup.add(types.InlineKeyboardButton("🗑 حذف محصول", callback_data=prefix + ":remove"))
    return markup


def render_cart(chat_id, customer_id):
    items = get_cart_items(customer_id)
    if not items:
        text = "🛒 سبد خرید شما خالی است."
    else:
        bot.send_message(chat_id, "🛒 سبد خرید شما")
        for item in items:
            product_id, name, seller_id, shop, quantity, price, subtotal = item
            bot.send_message(chat_id,
                f"🧴 محصول: {name}\n🏪 فروشنده: {shop}\n"
                f"📦 تعداد: {quantity}\n💰 قیمت واحد: {price:,.2f}\n"
                f"💵 مبلغ کل: {subtotal:,.2f}",
                reply_markup=cart_controls(customer_id, item))
        text = f"💳 مبلغ نهایی سبد خرید: {sum(i[6] for i in items):,.2f}"
    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "✅ ثبت نهایی سفارش",
            callback_data="checkout"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "🛍 ادامه خرید",
            callback_data="cart_continue"
        )
    )

    bot.send_message(chat_id, text, reply_markup=markup)


@bot.message_handler(func=lambda m: m.text == "🛒 سبد خرید")
def show_cart(message):
    if not private_chat_required(message):
        return
    try:
        customer = get_customer_by_telegram(message.from_user.id)
        if not customer:
            bot.send_message(message.chat.id, "🔐 ابتدا وارد حساب کاربری خود شوید.")
            return
        render_cart(message.chat.id, customer["customer_id"])
    except Exception:
        logging.exception("Show cart failed")
        bot.send_message(message.chat.id, "❌ خطا در دریافت سبد خرید.")


@bot.callback_query_handler(func=lambda c: bool(c.data) and (c.data.startswith("cart:") or c.data == "cart_continue"))
def handle_cart_action(call):
    if not call.message or call.message.chat.type != "private" or call.message.chat.id != call.from_user.id:
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
        return
    chat_id = call.message.chat.id
    try:
        if call.data == "cart_continue":
           bot.answer_callback_query(call.id)
           show_product_catalog(chat_id)
           return
        customer = get_customer_by_telegram(call.from_user.id)
        _, cid, sid, pid, old_qty, action = call.data.split(":")
        cid, sid, pid, old_qty = map(int, (cid, sid, pid, old_qty))
        if not customer or customer["customer_id"] != cid:
            bot.answer_callback_query(call.id, "ابتدا وارد حساب مربوطه شوید.", show_alert=True)
            return
        item = next((i for i in get_cart_items(cid) if i[0] == pid and i[2] == sid), None)
        if item is None or item[4] != old_qty:
            bot.answer_callback_query(call.id, "سبد تغییر کرده است؛ دوباره آن را باز کنید.", show_alert=True)
            return
        if action not in ("plus", "minus", "remove") or (action == "minus" and old_qty <= 1):
            bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
            return
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=None)
        if action == "remove":
            success, result = remove_cart_item(cid, sid, pid)
        else:
            success, result = update_cart_quantity(cid, sid, pid, old_qty + (1 if action == "plus" else -1))
        bot.answer_callback_query(call.id, str(result)[:190], show_alert=True)
        render_cart(chat_id, cid)
    except Exception:
        logging.exception("Cart action failed")
        try:
            bot.answer_callback_query(call.id, "خطا در انجام درخواست.", show_alert=True)
        except Exception:
            pass
        bot.send_message(chat_id, "❌ لطفاً سبد خرید را دوباره باز کنید.")


# ==============================
# Order Tracking
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "📦 پیگیری سفارش"
)
def track_order(message):

    if not private_chat_required(message):
        return

    try:
        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if not customer:
            bot.send_message(
                message.chat.id,
                "🔐 برای پیگیری سفارش ابتدا وارد شوید."
            )
            return

        customer_id = customer["customer_id"]
        orders = get_customer_orders(customer_id)

        if not orders:
            bot.send_message(
                message.chat.id,
                "📦 شما هنوز سفارشی ثبت نکرده‌اید."
            )
            return

        status_names = {
            "pending": "در انتظار پرداخت",
            "paid": "پرداخت‌شده",
            "processing": "در حال پردازش",
            "shipped": "ارسال‌شده",
            "delivered": "تحویل داده‌شده",
            "cancelled": "لغوشده"
        }

        bot.send_message(
            message.chat.id,
            "📦 سفارش‌های شما:"
        )

        for order in orders:

            status = status_names.get(
                order["status"],
                order["status"]
            )

            markup = types.InlineKeyboardMarkup()

            markup.add(
                types.InlineKeyboardButton(
                    "📋 مشاهده جزئیات سفارش",
                    callback_data=f"order_details:{order['order_id']}"
                )
            )

            bot.send_message(
                message.chat.id,
                f"📦 شماره سفارش: {order['order_id']}\n"
                f"📅 تاریخ ثبت: {order['created_at']:%Y-%m-%d}\n"
                f"💳 مبلغ کل: {order['total_amount']:,.2f}\n"
                f"📋 وضعیت: {status}",
                reply_markup=markup
            )

    except Exception:
        logging.exception("Order lookup failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت اطلاعات سفارش."
        )


# ==============================
# Support
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "☎️ پشتیبانی"
)
def support(message):

    if not private_chat_required(message):
        return

    bot.send_message(
        message.chat.id,
        "☎️ پشتیبانی فروشگاه لوازم آرایشی\n\n"
        "🌸 مشتری گرامی، به بخش پشتیبانی خوش آمدید.\n\n"
        "📦 مشکلات مربوط به سفارش\n"
        "💳 مشکلات مربوط به پرداخت\n"
        "🛍 سوالات مربوط به محصولات\n"
        "👤 مشکلات حساب کاربری\n\n"
        "این فروشگاه یک پروژه دانشگاهی است.\n"
        "در حال حاضر پشتیبانی آنلاین فعال نیست.\n\n"
        "از همراهی شما سپاسگزاریم. 🌷"
    )


# ==============================
# Login and Registration
# ==============================

@bot.message_handler(
    func=lambda m: m.text in [
        "🔐 ورود",
        "📝 ثبت‌نام"
    ]
)
def account_login(message):

    if not private_chat_required(message):
        return

    try:

        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if customer:

            bot.send_message(
                message.chat.id,
                "✅ شما قبلاً وارد حساب خود شده‌اید."
            )

            start(message)

            return

        token = create_token(
            message.from_user.id
        )

        page = (
            "register"
            if message.text == "📝 ثبت‌نام"
            else "login"
        )

        url = (
            f"{os.getenv('WEB_BASE_URL', 'http://127.0.0.1:5000').rstrip('/')}/"
            f"{page}?token={token}"
        )

        bot.send_message(
            message.chat.id,
            "🔐 لینک آزمایشی حساب کاربری:\n\n"
            f"{url}\n\n"
            "⏳ اعتبار لینک: ۵ دقیقه\n"
            "لینک را در مرورگر همین لپ‌تاپ باز کنید.",
            disable_web_page_preview=True
        )

    except Exception:

        logging.exception("Login link failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ایجاد لینک ورود."
        )


# ==============================
# Account Link Confirmation
# ==============================

def send_link_confirmation(
    customer_id,
    full_name,
    telegram_id
):

    request_id = create_link_request(
        customer_id,
        telegram_id
    )

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "✅ تأیید اتصال",
            callback_data=f"link_confirm:{request_id}"
        ),
        types.InlineKeyboardButton(
            "❌ لغو اتصال",
            callback_data=f"link_cancel:{request_id}"
        )
    )

    bot.send_message(
        telegram_id,
        "🔐 درخواست اتصال حساب کاربری\n\n"
        f"👤 نام مشتری: {full_name}\n\n"
        "آیا اتصال این حساب به تلگرام خود را تأیید می‌کنید؟\n\n"
        "⏳ اعتبار درخواست: ۵ دقیقه",
        reply_markup=markup
    )


# ==============================
# Handle Link Confirmation
# ==============================

@bot.callback_query_handler(
    func=lambda call: bool(call.data)
    and call.data.startswith(
        ("link_confirm:", "link_cancel:")
    )
)
def handle_link_confirmation(call):

    telegram_id = call.from_user.id

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != telegram_id
    ):

        bot.answer_callback_query(
            call.id,
            "درخواست نامعتبر است."
        )

        return

    action, request_id = call.data.split(":", 1)

    try:

        if action == "link_confirm":

            success, result = confirm_link_request(
                request_id,
                telegram_id
            )

            if success:

                revoke_user_tokens(telegram_id)

                revoke_user_link_requests(
                    telegram_id
                )

                result = (
                    "✅ حساب کاربری شما با موفقیت "
                    "به تلگرام متصل شد."
                )

        else:

            success = cancel_link_request(
                request_id,
                telegram_id
            )

            if success:

                result = "❌ درخواست اتصال لغو شد."

            else:

                result = (
                    "درخواست نامعتبر یا منقضی شده است."
                )

    except Exception:

        logging.exception("Account link failed")

        success = False

        result = "خطا در اتصال حساب. دوباره تلاش کنید."

    bot.answer_callback_query(
        call.id,
        result,
        show_alert=True
    )

    if success and call.message:

        bot.edit_message_text(
            result,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )

        if action == "link_confirm":

            show_main_menu(
                call.message.chat.id,
                telegram_id
            )

# ==============================
# Customer Reviews
# ==============================

@bot.message_handler(
    func=lambda m: m.text == "⭐ ثبت نظر و امتیاز"
)
def show_reviewable_products(message):

    if not private_chat_required(message):
        return

    try:

        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if not customer:
            bot.send_message(
                message.chat.id,
                "لطفاً ابتدا وارد حساب کاربری خود شوید."
            )
            return

        products = get_reviewable_products(
            customer["customer_id"]
        )

        if not products:
            bot.send_message(
                message.chat.id,
                "محصولی برای ثبت نظر وجود ندارد."
            )
            return

        for product in products:

            markup = types.InlineKeyboardMarkup()

            markup.add(
                types.InlineKeyboardButton(
                    "⭐ ثبت نظر",
                    callback_data=(
                        f"review_select:{product['order_item_id']}"
                    )
                )
            )

            bot.send_message(
                message.chat.id,
                f"🛍 محصول: {product['product_name']}\n"
                f"🏪 فروشنده: {product['seller_name']}\n"
                f"📦 شماره سفارش: {product['order_id']}",
                reply_markup=markup
            )

    except Exception:

        logging.exception("Review products lookup failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در دریافت محصولات."

        )
        # ==============================
# Select Review Rating
# ==============================

@bot.callback_query_handler(
    func=lambda call: bool(call.data)
    and call.data.startswith("review_select:")
)
def select_review_rating(call):

    if call.message.chat.type != "private":
        bot.answer_callback_query(call.id)
        return

    try:

        customer = get_customer_by_telegram(
            call.from_user.id
        )

        if not customer:
            bot.answer_callback_query(
                call.id,
                "ابتدا وارد حساب کاربری شوید.",
                show_alert=True
            )
            return

        order_item_id = int(
            call.data.split(":")[1]
        )

        products = get_reviewable_products(
            customer["customer_id"]
        )

        if not any(
            p["order_item_id"] == order_item_id
            for p in products
        ):
            bot.answer_callback_query(
                call.id,
                "امکان ثبت نظر وجود ندارد.",
                show_alert=True
            )
            return

        markup = types.InlineKeyboardMarkup(
            row_width=1
        )

        for rating in range(1, 6):

            markup.add(
                types.InlineKeyboardButton(
                    "⭐" * rating,
                    callback_data=(
                        f"review_rating:{order_item_id}:{rating}"
                    )
                )
            )

        bot.answer_callback_query(call.id)

        bot.send_message(
            call.message.chat.id,
            "لطفاً امتیاز خود را انتخاب کنید:",
            reply_markup=markup
        )

    except Exception:

        logging.exception("Review selection failed")

        bot.answer_callback_query(
            call.id,
            "خطا در انتخاب محصول.",
            show_alert=True
        )
        # ==============================
# Receive Review Rating
# ==============================

@bot.callback_query_handler(
    func=lambda call: bool(call.data)
    and call.data.startswith("review_rating:")
)
def receive_review_rating(call):

    if call.message.chat.type != "private":
        bot.answer_callback_query(call.id)
        return

    try:

        customer = get_customer_by_telegram(
            call.from_user.id
        )

        if not customer:
            bot.answer_callback_query(
                call.id,
                "ابتدا وارد حساب کاربری شوید.",
                show_alert=True
            )
            return

        _, item_id, rating = call.data.split(":")

        order_item_id = int(item_id)
        rating = int(rating)

        products = get_reviewable_products(
            customer["customer_id"]
        )

        if not 1 <= rating <= 5 or not any(
            p["order_item_id"] == order_item_id
            for p in products
        ):
            bot.answer_callback_query(
                call.id,
                "امکان ثبت نظر وجود ندارد.",
                show_alert=True
            )
            return

        bot.answer_callback_query(call.id)

        bot.clear_step_handler_by_chat_id(
            call.message.chat.id
        )

        message = bot.send_message(
            call.message.chat.id,
            f"امتیاز شما: {'⭐' * rating}\n\n"
            "لطفاً متن نظر خود را بنویسید.\n"
            "برای ثبت بدون متن، /skip را ارسال کنید.\n"
            "برای انصراف، /cancel را ارسال کنید."
        )

        bot.register_next_step_handler(
            message,
            save_customer_review,
            customer["customer_id"],
            order_item_id,
            rating
        )

    except Exception:

        logging.exception("Review rating failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت امتیاز."
        )
        # ==============================
# Save Customer Review
# ==============================

def save_customer_review(
    message,
    customer_id,
    order_item_id,
    rating
):

    if not private_chat_required(message):
        return

    try:

        customer = get_customer_by_telegram(
            message.from_user.id
        )

        if not customer or customer["customer_id"] != customer_id:
            bot.send_message(
                message.chat.id,
                "لطفاً دوباره وارد حساب کاربری شوید."
            )
            return

        if message.text == "/cancel":

            bot.send_message(
                message.chat.id,
                "ثبت نظر لغو شد."
            )

            show_main_menu(
                message.chat.id,
                message.from_user.id
            )
            return

        if message.text in ("/start", "/menu"):

            show_main_menu(
                message.chat.id,
                message.from_user.id
            )
            return

        if not message.text or len(message.text) > 1000:

            msg = bot.send_message(
                message.chat.id,
                "لطفاً متنی حداکثر ۱۰۰۰ کاراکتری ارسال کنید."
            )

            bot.register_next_step_handler(
                msg,
                save_customer_review,
                customer_id,
                order_item_id,
                rating
            )
            return

        body = (
            None
            if message.text == "/skip"
            else message.text
        )

        success, result = submit_review(
            customer_id,
            order_item_id,
            rating,
            body
        )

        bot.send_message(
            message.chat.id,
            ("✅ " if success else "❌ ") + result
        )

        show_main_menu(
            message.chat.id,
            message.from_user.id
        )

    except Exception:

        logging.exception("Save review failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ثبت نظر."
        )
# ==============================
# Unknown Messages
# ==============================



@bot.callback_query_handler(func=lambda call: call.data == "checkout")
def handle_checkout(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
        return

    customer = get_customer_by_telegram(call.from_user.id)

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    customer_id = customer["customer_id"]

    bot.answer_callback_query(call.id)

    success, result = create_order(customer_id)

    if not success:
        bot.send_message(call.message.chat.id, str(result))
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "💳 پرداخت آزمایشی",
            callback_data=f"pay:{result['order_id']}"
        )
    )

    bot.send_message(
        call.message.chat.id,
        "✅ سفارش شما با موفقیت ثبت شد.\n\n"
        f"📦 شماره سفارش: {result['order_id']}\n"
        f"💳 مبلغ کل: {result['total_amount']:,.2f}\n"
        "📋 وضعیت: در انتظار پرداخت\n\n"
        "🌸 از خرید شما سپاسگزاریم.",
        reply_markup=markup
    )
  
@bot.callback_query_handler(
    func=lambda call: call.data.startswith("order_details:")
)
def show_order_details(call):
    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
        return

    try:
        customer = get_customer_by_telegram(call.from_user.id)

        if not customer:
            bot.answer_callback_query(
                call.id,
                "ابتدا وارد حساب کاربری شوید.",
                show_alert=True
            )
            return

        bot.answer_callback_query(call.id)

        customer_id = customer["customer_id"]
        order_id = int(call.data.split(":")[1])

        details = get_order_details(customer_id, order_id)

        if not details:
            bot.send_message(
                call.message.chat.id,
                "❌ سفارش موردنظر یافت نشد."
            )
            return

        status_names = {
            "pending": "در انتظار پرداخت",
            "paid": "پرداخت‌شده",
            "processing": "در حال پردازش",
            "shipped": "ارسال‌شده",
            "delivered": "تحویل داده‌شده",
            "cancelled": "لغوشده"
        }

        text = (
            f"📦 جزئیات سفارش شماره {order_id}\n\n"
            f"📅 تاریخ ثبت: {details['created_at']:%Y-%m-%d}\n\n"
            "🛍 محصولات سفارش:\n\n"
        )

        for item in details["items"]:
            text += (
                f"🧴 محصول: {item['product_name']}\n"
                f"🏪 فروشنده: {item['seller_name']}\n"
                f"📦 تعداد: {item['quantity']}\n"
                f"💰 قیمت واحد: {item['unit_price']:,.2f}\n"
                f"💵 مبلغ کل: {item['subtotal']:,.2f}\n\n"
            )

        text += (
            f"💳 مبلغ نهایی: {details['total_amount']:,.2f}\n\n"
            "📋 تاریخچه وضعیت سفارش:\n"
        )

        for history in details["history"]:
            status = status_names.get(
                history["status"],
                history["status"]
            )

            text += (
                f"▪️ {status}\n"
                f"📅 {history['changed_at']:%Y-%m-%d %H:%M} UTC\n"
            )

        payment = details.get("payment")

        if payment:
            text += (
                "\n🧾 اطلاعات پرداخت:\n"
                f"شماره پرداخت: {payment['payment_id']}\n"
                f"مبلغ پرداخت: {payment['amount']:,.2f}\n"
                f"روش پرداخت: {payment['method']}\n"
            )
        else:
            text += "\n⏳ پرداخت هنوز انجام نشده است."

        bot.send_message(call.message.chat.id, text)

    except Exception:
        logging.exception("Order details failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت جزئیات سفارش."
        )
        # =================================
# Address Management
# =================================

@bot.message_handler(
    func=lambda m: m.text == "📍 مدیریت آدرس‌ها"
)
def manage_addresses(message):

    if not private_chat_required(message):
        return

    customer = get_customer_by_telegram(
        message.from_user.id
    )

    if not customer:
        bot.send_message(
            message.chat.id,
            "🔐 ابتدا وارد حساب کاربری شوید."
        )
        return

    markup = types.InlineKeyboardMarkup(row_width=2)

    markup.add(
        types.InlineKeyboardButton(
            "📋 مشاهده آدرس‌ها",
            callback_data="address:list"
        ),
        types.InlineKeyboardButton(
            "➕ ثبت آدرس جدید",
            callback_data="address:add"
        ),
        types.InlineKeyboardButton(
            "✏️ ویرایش آدرس",
            callback_data="address:edit"
        ),
        types.InlineKeyboardButton(
            "🗑 حذف آدرس",
            callback_data="address:delete"
        )
    )

    bot.send_message(
        message.chat.id,
        "📍 مدیریت آدرس‌ها\n\n"
        "لطفاً عملیات موردنظر خود را انتخاب کنید.",
        reply_markup=markup
    )
    # =================================
# List Customer Addresses
# =================================

@bot.callback_query_handler(
    func=lambda call: call.data == "address:list"
)
def list_addresses(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    try:
        addresses = get_customer_addresses(
            customer["customer_id"]
        )

        if not addresses:
            bot.send_message(
                call.message.chat.id,
                "📭 هنوز آدرسی ثبت نکرده‌اید."
            )
            return

        for address in addresses:

            text = (
                f"📍 آدرس شماره {address['address_id']}\n\n"
                f"🏙 استان: {address['province']}\n"
                f"🏘 شهر: {address['city']}\n"
                f"🏠 نشانی: {address['street']}\n"
                f"📮 کد پستی: {address['postal_code']}"
            )

            bot.send_message(
                call.message.chat.id,
                text
            )

    except Exception:
        logging.exception("Address lookup failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در دریافت آدرس‌ها."
        )
        # =================================
# Add Customer Address
# =================================

@bot.callback_query_handler(
    func=lambda call: call.data == "address:add"
)
def start_add_address(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    msg = bot.send_message(
        call.message.chat.id,
        "📍 ثبت آدرس جدید\n\n"
        "اطلاعات زیر را در چهار خط وارد کنید:\n\n"
        "استان\n"
        "شهر\n"
        "نشانی کامل\n"
        "کد پستی ۱۰ رقمی\n\n"
        "برای انصراف /cancel را ارسال کنید."
    )

    bot.register_next_step_handler(
        msg,
        save_new_address,
        customer["customer_id"]
    )


def save_new_address(message, expected_customer_id):

    if not private_chat_required(message):
        return

    if message.text == "/cancel":
        bot.send_message(
            message.chat.id,
            "ثبت آدرس لغو شد."
        )
        return
    if message.text in (
        "/start",
        "🛍 محصولات",
        "📂 دسته‌بندی‌ها",
        "🔍 جستجوی محصول",
        "🏷 برندها",
        "🧴 نوع پوست",
        "🛒 سبد خرید",
        "📦 پیگیری سفارش",
        "📍 مدیریت آدرس‌ها",
        "☎️ پشتیبانی"
    ):
        bot.send_message(
            message.chat.id,
            "ثبت آدرس لغو شد."
        )

        show_main_menu(
            message.chat.id,
            message.from_user.id
        )
        return
    customer = get_customer_by_telegram(
        message.from_user.id
    )

    if (
        not customer
        or customer["customer_id"] != expected_customer_id
    ):
        bot.send_message(
            message.chat.id,
            "🔐 لطفاً دوباره وارد حساب شوید."
        )
        return

    parts = [
        line.strip()
        for line in (message.text or "").splitlines()
    ]

    if len(parts) != 4 or not all(parts):
        msg = bot.send_message(
            message.chat.id,
            "❌ اطلاعات را دقیقاً در چهار خط وارد کنید."
        )
        bot.register_next_step_handler(
            msg, save_new_address, expected_customer_id
        )
        return

    province, city, street, postal_code = parts

    if (
        len(province) > 50
        or len(city) > 50
        or len(street) > 255
        or len(postal_code) != 10
        or not postal_code.isdecimal()
    ):
        msg = bot.send_message(
            message.chat.id,
            "❌ اطلاعات یا کد پستی نامعتبر است.\n"
            "لطفاً هر چهار خط را دوباره وارد کنید."
        )
        bot.register_next_step_handler(
            msg, save_new_address, expected_customer_id
        )
        return

    try:
        success, result = add_address(
            customer["customer_id"],
            province,
            city,
            street,
            postal_code
        )

        if success:
            bot.send_message(
                message.chat.id,
                "✅ آدرس شما با موفقیت ثبت شد.\n\n"
                f"📍 شماره آدرس: {result['address_id']}"
            )
        else:
            bot.send_message(
                message.chat.id,
                str(result)
            )

    except Exception:
        logging.exception("Address creation failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ثبت آدرس."
        )
        # =================================
# Edit Customer Address
# =================================

@bot.callback_query_handler(
    func=lambda call: call.data == "address:edit"
)
def start_edit_address(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    addresses = get_customer_addresses(
        customer["customer_id"]
    )

    if not addresses:
        bot.send_message(
            call.message.chat.id,
            "📭 هنوز آدرسی ثبت نکرده‌اید."
        )
        return

    text = "✏️ ویرایش آدرس\n\n"

    for address in addresses:
        text += (
            f"📍 شماره آدرس: {address['address_id']}\n"
            f"🏙 شهر: {address['city']}\n"
            f"🏠 نشانی: {address['street']}\n\n"
        )

    text += (
        "اطلاعات جدید را در پنج خط وارد کنید:\n\n"
        "شماره آدرس\n"
        "استان\n"
        "شهر\n"
        "نشانی جدید\n"
        "کد پستی\n\n"
        "برای انصراف /cancel را ارسال کنید."
    )

    msg = bot.send_message(
        call.message.chat.id,
        text
    )

    bot.register_next_step_handler(
        msg,
        save_edited_address,
        customer["customer_id"]
    )


def save_edited_address(message, expected_customer_id):

    if not private_chat_required(message):
        return

    if message.text == "/cancel":
        bot.send_message(
            message.chat.id,
            "ویرایش آدرس لغو شد."
        )
        return

    customer = get_customer_by_telegram(
        message.from_user.id
    )

    if (
        not customer
        or customer["customer_id"] != expected_customer_id
    ):
        bot.send_message(
            message.chat.id,
            "🔐 لطفاً دوباره وارد حساب شوید."
        )
        return

    parts = [
        line.strip()
        for line in (message.text or "").splitlines()
    ]

    if (
        len(parts) != 5
        or not all(parts)
        or not parts[0].isdecimal()
        or len(parts[0]) > 10
    ):
        msg = bot.send_message(
            message.chat.id,
            "❌ اطلاعات را در پنج خط صحیح وارد کنید."
        )
        bot.register_next_step_handler(
            msg,
            save_edited_address,
            expected_customer_id
        )
        return

    address_id = int(parts[0])
    province, city, street, postal_code = parts[1:]

    if (
        not 0 < address_id <= 2147483647
        or len(province) > 50
        or len(city) > 50
        or len(street) > 255
        or len(postal_code) != 10
        or not postal_code.isdecimal()
    ):
        msg = bot.send_message(
            message.chat.id,
            "❌ اطلاعات نامعتبر است. دوباره وارد کنید."
        )
        bot.register_next_step_handler(
            msg,
            save_edited_address,
            expected_customer_id
        )
        return

    try:
        success, result = update_address(
            customer["customer_id"],
            address_id,
            province,
            city,
            street,
            postal_code
        )

        if success:
            bot.send_message(
                message.chat.id,
                "✅ آدرس با موفقیت ویرایش شد."
            )
        else:
            bot.send_message(
                message.chat.id,
                str(result)
            )

    except Exception:
        logging.exception("Address update failed")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ویرایش آدرس."
        )
        # =================================
# Delete Customer Address
# =================================

@bot.callback_query_handler(
    func=lambda call: call.data == "address:delete"
)
def start_delete_address(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

        bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    bot.answer_callback_query(call.id)

    addresses = get_customer_addresses(
        customer["customer_id"]
    )

    if not addresses:
        bot.send_message(
            call.message.chat.id,
            "📭 هنوز آدرسی ثبت نکرده‌اید."
        )
        return

    markup = types.InlineKeyboardMarkup()

    for address in addresses:
        markup.add(
            types.InlineKeyboardButton(
                f"🗑 آدرس {address['address_id']} - {address['city']}",
                callback_data=f"address:confirm_delete:{address['address_id']}"
            )
        )

    bot.send_message(
        call.message.chat.id,
        "🗑 حذف آدرس\n\n"
        "آدرس موردنظر برای حذف را انتخاب کنید.",
        reply_markup=markup
    )


@bot.callback_query_handler(
    func=lambda call: bool(call.data)
    and call.data.startswith("address:confirm_delete:")
)
def confirm_delete_address(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    address_id = int(call.data.split(":")[-1])

    markup = types.InlineKeyboardMarkup(row_width=2)

    markup.add(
        types.InlineKeyboardButton(
            "✅ تأیید حذف",
            callback_data=f"address:remove:{customer['customer_id']}:{address_id}"
        ),
        types.InlineKeyboardButton(
            "❌ انصراف",
            callback_data="address:cancel_delete"
        )
    )

    bot.send_message(
        call.message.chat.id,
        f"⚠️ آیا از حذف آدرس شماره {address_id} مطمئن هستید؟",
        reply_markup=markup
    )


@bot.callback_query_handler(
    func=lambda call: bool(call.data)
    and call.data.startswith("address:remove:")
)
def remove_customer_address(call):

    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(
            call.id, "درخواست نامعتبر است."
        )
        return

    customer = get_customer_by_telegram(
        call.from_user.id
    )

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)

    try:
        parts = call.data.split(":")
        expected_customer_id = int(parts[2])
        address_id = int(parts[3])

        if customer["customer_id"] != expected_customer_id:
            bot.send_message(
                call.message.chat.id,
                "❌ درخواست نامعتبر است."
            )
            return

        success, result = delete_address(
            customer["customer_id"],
            address_id
        )

        if success:
            bot.send_message(
                call.message.chat.id,
                "✅ آدرس با موفقیت حذف شد."
            )
        else:
            bot.send_message(
                call.message.chat.id,
                str(result)
            )

    except Exception:
        logging.exception("Address deletion failed")

        bot.send_message(
            call.message.chat.id,
            "❌ خطا در حذف آدرس."
        )


@bot.callback_query_handler(
    func=lambda call: call.data == "address:cancel_delete"
)
def cancel_delete_address(call):

    bot.answer_callback_query(call.id)

    if (
        call.message
        and call.message.chat.type == "private"
        and call.message.chat.id == call.from_user.id
    ):
        bot.edit_message_text(
            "❌ عملیات حذف آدرس لغو شد.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )
@bot.message_handler(func=lambda m: True)
def unknown_message(message):
    bot.send_message(
        message.chat.id,
        "لطفاً یکی از گزینه‌های منو را انتخاب کنید."
    )
# ==============================
# Run Bot
# ==============================


@bot.callback_query_handler(
    func=lambda call: bool(call.data) and call.data.startswith("pay:")
)
def payment_callback(call):
    if (
        not call.message
        or call.message.chat.type != "private"
        or call.message.chat.id != call.from_user.id
    ):
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.")
        return

    customer = get_customer_by_telegram(call.from_user.id)

    if not customer:
        bot.answer_callback_query(
            call.id,
            "ابتدا وارد حساب کاربری شوید.",
            show_alert=True
        )
        return

    customer_id = customer["customer_id"]

    try:
        order_id = int(call.data.split(":")[1])
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "شماره سفارش نامعتبر است.")
        return

    bot.answer_callback_query(call.id)

    success, result = pay_order(customer_id, order_id)

    if not success:
        bot.send_message(call.message.chat.id, str(result))
        return

    bot.edit_message_reply_markup(
        call.message.chat.id,
        call.message.message_id,
        reply_markup=None
    )

    bot.send_message(
        call.message.chat.id,
        "✅ پرداخت آزمایشی با موفقیت انجام شد.\n\n"
        f"📦 شماره سفارش: {result['order_id']}\n"
        f"🧾 شماره پرداخت: {result['payment_id']}\n"
        f"💰 مبلغ پرداخت: {result['amount']:,.2f}\n"
        "📋 وضعیت: پرداخت‌شده\n"
        "💳 روش پرداخت: آزمایشی\n\n"
              "🌸 از خرید شما سپاسگزاریم."
    )

    show_main_menu(
        call.message.chat.id,
        call.from_user.id
    )


def run_bot():
    print("Cosmetics Store Bot started...")

    bot.infinity_polling()


if __name__ == "__main__":
    run_bot()