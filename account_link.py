import secrets
import time
from threading import Lock

from auth import link_telegram_account


LINK_EXPIRATION = 300

pending_links = {}
link_lock = Lock()


# ==============================
# Create Link Request
# ==============================

def create_link_request(customer_id, telegram_id):

    with link_lock:

        now = time.monotonic()

        for key, data in list(pending_links.items()):

            if (
                data["expires_at"] <= now
                or data["telegram_id"] == telegram_id
            ):
                del pending_links[key]

        request_id = secrets.token_urlsafe(24)

        pending_links[request_id] = {
            "customer_id": customer_id,
            "telegram_id": telegram_id,
            "expires_at": now + LINK_EXPIRATION
        }

        return request_id


# ==============================
# Consume Link Request
# ==============================

def consume_link_request(request_id, telegram_id):

    with link_lock:

        data = pending_links.get(request_id)

        if data is None:
            return None

        if time.monotonic() >= data["expires_at"]:

            del pending_links[request_id]
            return None

        if data["telegram_id"] != telegram_id:
            return None

        del pending_links[request_id]

        return data


# ==============================
# Confirm Account Link
# ==============================

def confirm_link_request(request_id, telegram_id):

    data = consume_link_request(
        request_id,
        telegram_id
    )

    if data is None:

        return False, (
            "درخواست نامعتبر یا منقضی شده است."
        )

    return link_telegram_account(
        data["customer_id"],
        telegram_id
    )


# ==============================
# Cancel Account Link
# ==============================

def cancel_link_request(request_id, telegram_id):

    data = consume_link_request(
        request_id,
        telegram_id
    )

    if data is None:
        return False

    return True
def revoke_user_link_requests(telegram_id):

    with link_lock:

        for key, data in list(pending_links.items()):

            if data["telegram_id"] == telegram_id:

                del pending_links[key]