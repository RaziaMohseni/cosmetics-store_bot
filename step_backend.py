from telebot import Handler
from telebot.handler_backends import HandlerBackend

from database import get_connection
from conversation_state import save_state, clear_state


class PostgresHandlerBackend(HandlerBackend):

    ALLOWED_HANDLERS = {
        "search_result",
        "save_new_address",
        "save_edited_address",
        "save_customer_review"
    }

    def register_handler(self, handler_group_id, handler):
        name = handler.callback.__name__

        if name not in self.ALLOWED_HANDLERS:
            raise ValueError(f"Unsupported handler: {name}")

        save_state(
            handler_group_id,
            name,
            {
                "args": list(handler.args),
                "kwargs": handler.kwargs
            }
        )

    def clear_handlers(self, handler_group_id):
        clear_state(handler_group_id)

    def get_handlers(self, handler_group_id):
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    DELETE FROM bot_runtime.conversation_state
                    WHERE chat_id = %s
                    RETURNING handler_name, handler_args
                """, (handler_group_id,))

                row = cur.fetchone()

        if row is None:
            return None

        name, payload = row

        if name not in self.ALLOWED_HANDLERS:
            raise ValueError(f"Unsupported handler: {name}")

        import bot as bot_module

        callback = getattr(bot_module, name)

        return [
            Handler(
                callback,
                *payload.get("args", []),
                **payload.get("kwargs", {})
            )
        ]
