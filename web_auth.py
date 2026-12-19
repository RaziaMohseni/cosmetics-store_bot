
import os
import logging

from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect

from flask import (
    Flask,
    render_template_string,
    request,
    session,
    redirect,
    url_for
)

from auth import (
    authenticate_customer,
    register_customer
)

from auth_token import (
    validate_token,
    consume_token
)

from bot import send_link_confirmation


# ==============================
# Application Configuration
# ==============================

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("AUTH_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("AUTH_SECRET_KEY is missing")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=16384
)

csrf = CSRFProtect(app)

# Prevent login tokens from appearing in access logs
logging.getLogger("werkzeug").setLevel(logging.WARNING)


# ==============================
# Security Headers
# ==============================

@app.after_request
def security_headers(response):

    response.headers["Cache-Control"] = "no-store"

    response.headers["Referrer-Policy"] = "same-origin"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    return response


# ==============================
# HTML and CSS
# ==============================

HTML = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">

<head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <title>Cosmetics Store</title>

    <style>

        * {
            box-sizing: border-box;
        }

        body {
            font-family: Tahoma, sans-serif;
            background: #fdf2f8;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
            padding: 20px;
        }

        .card {
            background: white;
            padding: 35px;
            border-radius: 20px;
            width: 100%;
            max-width: 420px;
            box-shadow: 0 10px 35px #00000015;
            text-align: center;
        }

        h1 {
            color: #9d174d;
            font-size: 24px;
        }

        h2 {
            font-size: 21px;
        }

        p {
            color: #64748b;
            line-height: 1.8;
        }

        input {
            width: 100%;
            padding: 13px;
            margin: 8px 0;
            border: 1px solid #ddd;
            border-radius: 10px;
            font-size: 14px;
        }

        input:focus {
            outline: none;
            border-color: #be185d;
        }

        button {
            width: 100%;
            padding: 13px;
            margin-top: 15px;
            background: #be185d;
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            cursor: pointer;
        }

        button:hover {
            background: #9d174d;
        }

        a {
            display: block;
            margin-top: 20px;
            color: #be185d;
            text-decoration: none;
        }

        .error {
            background: #fee2e2;
            color: #b91c1c;
            padding: 12px;
            border-radius: 10px;
            margin: 15px 0;
            font-size: 14px;
            line-height: 1.8;
        }

        .success {
            background: #dcfce7;
            color: #166534;
            padding: 12px;
            border-radius: 10px;
            margin: 15px 0;
            font-size: 14px;
            line-height: 1.8;
        }

        .info {
            background: #fce7f3;
            color: #9d174d;
            padding: 12px;
            border-radius: 10px;
            margin: 15px 0;
            font-size: 13px;
            line-height: 1.8;
        }

        .telegram-button {
            background: #229ED9;
            color: white;
            padding: 13px;
            border-radius: 10px;
        }

    </style>

</head>

<body>

    <div class="card">

        <h1>🌸 Cosmetics Store</h1>

        <h2>{{ title }}</h2>

        <p>به فروشگاه لوازم آرایشی خوش آمدید.</p>

        {% if telegram_mode and not completed %}

            <div class="info">
                🔐 اتصال حساب به تلگرام
                <br>
                پس از ورود، درخواست اتصال را در ربات
                تأیید کنید.
            </div>

        {% endif %}

        {% if error %}

            <div class="error">
                {{ error }}
            </div>

        {% endif %}

        {% if success %}

            <div class="success">
                {{ success }}
            </div>

        {% endif %}

        {% if not completed and not invalid_token %}

            <form method="POST">

                <input type="hidden"
                       name="csrf_token"
                       value="{{ csrf_token() }}">

                {% if register %}

                    <input type="text"
                           name="full_name"
                           placeholder="نام و نام خانوادگی"
                           autocomplete="name"
                           maxlength="150"
                           required>

                {% endif %}

                <input type="email"
                       name="email"
                       placeholder="ایمیل"
                       autocomplete="email"
                       maxlength="254"
                       required>

                {% if register %}

                    <input type="tel"
                           name="phone"
                           placeholder="شماره تماس (اختیاری)"
                           autocomplete="tel"
                           maxlength="30">

                {% endif %}

                <input type="password"
                       name="password"
                       placeholder="رمز عبور"
                       maxlength="128"
                       autocomplete="{{ 'new-password' if register else 'current-password' }}"
                       required>

                {% if register %}

                    <input type="password"
                           name="confirm_password"
                           placeholder="تکرار رمز عبور"
                           maxlength="128"
                           autocomplete="new-password"
                           required>

                {% endif %}

                <button type="submit">
                    {{ title }}
                </button>

            </form>

            {% if register %}

                <a href="{{ url_for('login') }}">
                    قبلاً ثبت‌نام کرده‌اید؟ وارد شوید
                </a>

            {% else %}

                <a href="{{ url_for('register') }}">
                    حساب کاربری ندارید؟ ثبت‌نام کنید
                </a>

            {% endif %}

        {% endif %}

        {% if completed or invalid_token %}

            <a class="telegram-button"
               href="https://t.me/cosmetics_store_sbu_bot">
                بازگشت به ربات تلگرام
            </a>

        {% endif %}

    </div>

</body>
</html>
"""


# ==============================
# Render Authentication Page
# ==============================

def render_auth_page(
    register=False,
    error=None,
    success=None,
    completed=False,
    invalid_token=False,
    telegram_mode=False
):

    title = (
        "ثبت‌نام"
        if register
        else "ورود به حساب کاربری"
    )

    return render_template_string(
        HTML,
        title=title,
        register=register,
        error=error,
        success=success,
        completed=completed,
        invalid_token=invalid_token,
        telegram_mode=telegram_mode
    )


# ==============================
# Receive Telegram Token
# ==============================

def capture_telegram_token():

    if request.method != "GET":
        return None

    if "token" not in request.args:
        return None

    token = request.args.get("token", "")

    session.clear()

    if not token or validate_token(token) is None:

        session["invalid_telegram_token"] = True

    else:

        session["telegram_token"] = token

    # Remove token from the browser address
    return redirect(
        url_for(request.endpoint)
    )


# ==============================
# Check Telegram Token
# ==============================

def telegram_token_is_invalid():

    if session.get("invalid_telegram_token"):
        return True

    token = session.get("telegram_token")

    if token and validate_token(token) is None:

        session.pop("telegram_token", None)

        session["invalid_telegram_token"] = True

        return True

    return False


# ==============================
# Request Telegram Confirmation
# ==============================

def request_telegram_confirmation(customer):

    token = session.get("telegram_token")

    if not token:
        return False, "لینک ورود تلگرام وجود ندارد."

    telegram_id = consume_token(token)

    session.pop("telegram_token", None)

    session["invalid_telegram_token"] = True

    if telegram_id is None:

        return False, (
            "لینک ورود منقضی شده است. "
            "از ربات لینک جدید دریافت کنید."
        )

    try:

        send_link_confirmation(
            customer["customer_id"],
            customer["full_name"],
            telegram_id
        )

    except Exception:

        app.logger.error(
            "Failed to send Telegram confirmation"
        )

        return False, (
            "ارسال پیام تأیید ناموفق بود. "
            "از ربات لینک جدید دریافت کنید."
        )

    return True, (
        "رمز عبور شما تأیید شد. "
        "به تلگرام برگردید و دکمه تأیید اتصال را بزنید."
    )


# ==============================
# Login
# ==============================

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():

    token_redirect = capture_telegram_token()

    if token_redirect is not None:
        return token_redirect

    if telegram_token_is_invalid():

        return render_auth_page(
            error=(
                "لینک نامعتبر، مصرف‌شده یا منقضی شده است. "
                "از ربات لینک جدید دریافت کنید."
            ),
            invalid_token=True
        )

    error = None
    success = None
    completed = False

    telegram_mode = bool(
        session.get("telegram_token")
    )

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not email or not password:

            error = "ایمیل و رمز عبور را وارد کنید."

        elif len(password) > 128:

            error = "رمز عبور نامعتبر است."

        else:

            try:

                customer = authenticate_customer(
                    email,
                    password
                )

                if customer is None:

                    error = "ایمیل یا رمز عبور اشتباه است."

                elif telegram_mode:

                    status, result = (
                        request_telegram_confirmation(
                            customer
                        )
                    )

                    if status:

                        success = result
                        completed = True

                    else:

                        error = result

                        return render_auth_page(
                            error=error,
                            invalid_token=True
                        )

                else:

                    success = (
                        f"✅ {customer['full_name']} عزیز، "
                        "رمز عبور شما تأیید شد."
                    )

            except Exception:

                app.logger.error("Login failed")

                error = "خطا در انجام عملیات ورود."

    return render_auth_page(
        register=False,
        error=error,
        success=success,
        completed=completed,
        telegram_mode=telegram_mode
    )


# ==============================
# Registration
# ==============================

@app.route("/register", methods=["GET", "POST"])
def register():

    token_redirect = capture_telegram_token()

    if token_redirect is not None:
        return token_redirect

    if telegram_token_is_invalid():

        return render_auth_page(
            register=True,
            error=(
                "لینک نامعتبر یا منقضی شده است. "
                "از ربات لینک جدید دریافت کنید."
            ),
            invalid_token=True
        )

    error = None
    success = None

    telegram_mode = bool(
        session.get("telegram_token")
    )

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        phone = request.form.get(
            "phone", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not full_name:

            error = "نام و نام خانوادگی را وارد کنید."

        elif not email:

            error = "ایمیل را وارد کنید."

        elif not 8 <= len(password) <= 128:

            error = (
                "رمز عبور باید بین ۸ تا ۱۲۸ کاراکتر باشد."
            )

        elif password != confirm_password:

            error = (
                "رمز عبور و تکرار آن یکسان نیست."
            )

        else:

            try:

                status, result = register_customer(
                    full_name,
                    email,
                    password,
                    phone
                )

                if status:

                    success = (
                        "✅ ثبت‌نام با موفقیت انجام شد. "
                        "اکنون وارد حساب خود شوید."
                    )

                else:

                    error = result

            except Exception:

                app.logger.error("Registration failed")

                error = "خطا در ثبت اطلاعات مشتری."

    return render_auth_page(
        register=True,
        error=error,
        success=success,
        telegram_mode=telegram_mode
    )


# ==============================
# Run Application
# ==============================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
