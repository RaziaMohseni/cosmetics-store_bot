-- Cosmetics Store Telegram Bot
-- Persistent conversation state for Vercel deployment
-- Separate from the 16 core database tables

CREATE SCHEMA IF NOT EXISTS bot_runtime;

CREATE TABLE IF NOT EXISTS bot_runtime.conversation_state (
    chat_id BIGINT PRIMARY KEY,
    handler_name TEXT NOT NULL,
    handler_args JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
