# tray_app.py
"""
Wolf Hand Controller - Sistem tepsisi (tray icon) modu.
Uygulama arkaplanda sessizce çalışır, tray'den yönetilir.

Kurulum:   pip install pystray pillow
Çalıştır:  python tray_app.py
"""

import sys
import threading
import time

import cv2

import config
config.RUN_MODE = "desktop"   # overlay aktif kalsın

try:
    import pystray
    from pystray import MenuItem as Item, Menu
    from PIL import Image, ImageDraw
except ImportError:
    print("❌ Tray modu için ek paket gerekli:")
    print("   pip install pystray pillow")
    sys.exit(1)

from hand_engine import HandEngine
from controller import ActionController
from visualizer import HUDVisualizer
from overlay_manager import overlay


# ---------------------------------------------------------------------
#  ARKAPLAN JEST THREAD'İ
# ---------------------------------------------------------------------
class GestureWorker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.running = False
        self.paused = False
        self._stop_evt = threading.Event()
        self.engine = None
        self.controller = None
        self.viz = None
        self.cap = None
        self.show_preview = False   # Tray'den açılabilir

    # ------------------------------------------------------------------
    def run(self):
        self.running = True
        backend = cv2.CAP_DSHOW if config.IS_WINDOWS else 0
        self.cap = cv2.VideoCapture(config.CAM_INDEX, backend)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAM_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)

        if not self.cap.isOpened():
            overlay.show_message("❌ CAMERA ERROR", duration=3)
            self.running = False
            return

        self.engine = HandEngine()
        self.controller = ActionController()
        self.viz = HUDVisualizer()

        overlay.show_message("🐺 WOLF ACTIVATED", duration=1.5)

        while not self._stop_evt.is_set():
            if self.paused:
                time.sleep(0.1)
                continue

            success, img = self.cap.read()
            if not success:
                time.sleep(0.05)
                continue

            img = cv2.flip(img, 1)
            h, w, _ = img.shape
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            res = self.engine.process_frame(rgb)

            if res.multi_hand_landmarks:
                hand_lms = res.multi_hand_landmarks[0]
                label = self.engine.get_handedness_label(res, 0)
                visual_label = "Left" if label == "Right" else "Right"
                up = self.engine.get_finger_status(hand_lms, visual_label)
                cx = hand_lms.landmark[9].x
                self.controller.perform_actions(up, hand_lms, w, h, cx)

                if self.show_preview:
                    self.engine.mp_draw.draw_landmarks(
                        img, hand_lms,
                        self.engine.mp_hands.HAND_CONNECTIONS,
                    )

            if self.show_preview:
                cv2.imshow("Wolf Preview (tray)", img)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    self.show_preview = False
                    cv2.destroyWindow("Wolf Preview (tray)")
            else:
                # Pencere açık değilse CPU yemesin
                pass

        self._cleanup()

    def _cleanup(self):
        try:
            if self.cap:
                self.cap.release()
            cv2.destroyAllWindows()
            if self.engine:
                self.engine.close()
        except Exception:
            pass
        self.running = False

    def stop(self):
        self._stop_evt.set()


# ---------------------------------------------------------------------
#  TRAY İKONU
# ---------------------------------------------------------------------
def create_icon_image(color=(0, 200, 255)):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Basit bir kurt/pati simgesi yerine gradient daire
    d.ellipse((4, 4, 60, 60), fill=color, outline=(255, 255, 255, 255))
    d.ellipse((20, 18, 28, 28), fill=(0, 0, 0, 255))
    d.ellipse((36, 18, 44, 28), fill=(0, 0, 0, 255))
    d.polygon([(20, 40), (44, 40), (32, 52)], fill=(0, 0, 0, 255))
    return img


def main():
    worker = GestureWorker()
    worker.start()

    def on_toggle_pause(icon, item):
        worker.paused = not worker.paused
        overlay.show_message("⏸ PAUSED" if worker.paused else "▶ RESUMED")
        icon.update_menu()

    def on_toggle_preview(icon, item):
        worker.show_preview = not worker.show_preview
        if not worker.show_preview:
            try:
                cv2.destroyWindow("Wolf Preview (tray)")
            except Exception:
                pass
        icon.update_menu()

    def on_stats(icon, item):
        try:
            from stats_logger import stats
            print(stats.summary())
            overlay.show_message("📊 Stats printed to console", duration=2)
        except Exception as e:
            overlay.show_message(f"Stats error: {e}", duration=2)

    def on_exit(icon, item):
        overlay.show_message("👋 BYE", duration=1)
        worker.stop()
        time.sleep(0.5)
        icon.stop()

    menu = Menu(
        Item(lambda i: "▶ Resume" if worker.paused else "⏸ Pause",
             on_toggle_pause),
        Item(lambda i: "🙈 Hide Preview" if worker.show_preview
                       else "👁 Show Preview",
             on_toggle_preview),
        Item("📊 Print Stats", on_stats),
        Menu.SEPARATOR,
        Item("❌ Exit", on_exit),
    )

    icon = pystray.Icon(
        "wolf_hand_controller",
        create_icon_image(),
        "🐺 Wolf Hand Controller",
        menu,
    )
    icon.run()


if __name__ == "__main__":
    main()