# launcher.py
import sys
import threading
import time
import webview

import config
config.RUN_MODE = "web"  # overlay devre dışı, Flask aktif

from app import app, camera, engine


def start_flask():
    app.run(host="127.0.0.1", port=5000,
            debug=False, use_reloader=False, threaded=True)


def on_closed():
    """Pencere kapatıldığında kaynakları serbest bırak."""
    try:
        camera.release()
    except Exception:
        pass
    try:
        engine.close()
    except Exception:
        pass


if __name__ == "__main__":
    t = threading.Thread(target=start_flask, daemon=True)
    t.start()

    # Flask'ın ayağa kalkmasını bekle
    time.sleep(1.0)

    window = webview.create_window(
        title="🐺 Wolf Hand Controller v1.1",
        url="http://127.0.0.1:5000",
        width=1100,
        height=820,
        resizable=True,
        confirm_close=True,
    )
    window.events.closed += on_closed

    webview.start()
    sys.exit()