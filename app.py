import os
import hmac
import telebot

from flask import request, abort
from web_auth import app, csrf
from bot import bot

bot.threaded = False


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}, 200


@app.route("/webhook", methods=["POST"])
@csrf.exempt
def telegram_webhook():
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET")

    received = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not secret or not hmac.compare_digest(
        secret, received
    ):
        abort(403)

    update = telebot.types.Update.de_json(
        request.get_data(as_text=True)
    )

    if update.message:
        message = update.message

        if (
            message.chat.type == "private"
            and message.text in ("/start", "/menu")
        ):
            bot.clear_step_handler_by_chat_id(
                message.chat.id
            )

    bot.process_new_updates([update])
    return "OK", 200
