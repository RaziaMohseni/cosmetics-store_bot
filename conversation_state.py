from database import get_connection
from psycopg.types.json import Jsonb


def save_state(chat_id, handler_name, handler_args=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO bot_runtime.conversation_state
                    (chat_id, handler_name, handler_args)
                VALUES (%s, %s, %s)
                ON CONFLICT (chat_id)
                DO UPDATE SET
                    handler_name = EXCLUDED.handler_name,
                    handler_args = EXCLUDED.handler_args,
                    updated_at = NOW()
            """, (
                chat_id,
                handler_name,
                Jsonb(handler_args or [])
            ))


def get_state(chat_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT handler_name, handler_args
                FROM bot_runtime.conversation_state
                WHERE chat_id = %s
            """, (chat_id,))

            return cur.fetchone()


def clear_state(chat_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM bot_runtime.conversation_state
                WHERE chat_id = %s
            """, (chat_id,))
