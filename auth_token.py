
import secrets
import time
from threading import Lock

TOKEN_EXPIRATION = 300

pending_tokens = {}
token_lock = Lock()


# ==============================
# Create Token
# ==============================

def create_token(telegram_id):

    with token_lock:

        now = time.monotonic()

        for key, data in list(pending_tokens.items()):
            if (
                data["expires_at"] <= now
                or data["telegram_id"] == telegram_id
            ):
                del pending_tokens[key]

        token = secrets.token_urlsafe(32)

        pending_tokens[token] = {
            "telegram_id": telegram_id,
            "expires_at": now + TOKEN_EXPIRATION
        }

        return token


# ==============================
# Validate Token
# ==============================

def validate_token(token):

    with token_lock:

        data = pending_tokens.get(token)

        if data is None:
            return None

        if time.monotonic() >= data["expires_at"]:
            del pending_tokens[token]
            return None

        return data["telegram_id"]


# ==============================
# Consume Token
# ==============================

def consume_token(token):

    with token_lock:

        data = pending_tokens.pop(token, None)

        if data is None:
            return None

        if time.monotonic() >= data["expires_at"]:
            return None

        return data["telegram_id"]


# ==============================
# Revoke User Tokens
# ==============================

def revoke_user_tokens(telegram_id):

    with token_lock:

        for key, data in list(pending_tokens.items()):

            if data["telegram_id"] == telegram_id:

                del pending_tokens[key]
