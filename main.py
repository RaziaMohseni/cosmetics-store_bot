from threading import Thread

from bot import run_bot
from web_auth import app


if __name__ == "__main__":

    bot_thread = Thread(
        target=run_bot,
        daemon=True
    )

    bot_thread.start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )