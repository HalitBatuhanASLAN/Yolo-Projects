# app.py
import os
import sys
import time
import threading
import atexit

import cv2
from flask import Flask, render_template, Response, jsonify

import config
# Web modu — overlay otomatik no-op olur, Tkinter çakışması yok
config.RUN_MODE = "web"

from hand_engine import HandEngine
from controller import ActionController
from visualizer import HUDVisualizer


app = Flask(__name__)

# ---------------------------------------------------------------------
#  Tek kamera, kilitli erişim — birden çok istemci de görebilir
# ---------------------------------------------------------------------
class CameraStream:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init()
            return cls._instance

    def _init(self):
        backend = cv2.CAP_DSHOW if config.IS_WINDOWS else 0
        self.cap = cv2.VideoCapture(config.CAM_INDEX, backend)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAM_WIDTH_WEB)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT_WEB)
        self.cap.set(cv2.CAP_PROP_FPS,          config.CAM_FPS)
        self.read_lock = threading.Lock()
        if not self.cap.isOpened():
            print("❌ Kamera açılamadı.", file=sys.stderr)

    def read(self):
        with self.read_lock:
            return self.cap.read()

    def release(self):
        try:
            self.cap.release()
        except Exception:
            pass


camera     = CameraStream()
engine     = HandEngine()
controller = ActionController()
viz        = HUDVisualizer()

# Program kapanışında kaynakları serbest bırak
@atexit.register
def _cleanup():
    camera.release()
    engine.close()


# ---------------------------------------------------------------------
#  FRAME GENERATOR
# ---------------------------------------------------------------------
def generate_frames():
    prev_t = time.time()
    fps_smooth = 0.0

    while True:
        success, frame = camera.read()
        if not success:
            time.sleep(0.05)
            continue

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = engine.process_frame(img_rgb)

        finger_state = None
        gesture_name = "IDLE"
        action_msg   = None

        if results.multi_hand_landmarks:
            hand_lms = results.multi_hand_landmarks[0]
            hand_label = engine.get_handedness_label(results, 0)
            visual_label = "Left" if hand_label == "Right" else "Right"

            engine.mp_draw.draw_landmarks(
                frame, hand_lms, engine.mp_hands.HAND_CONNECTIONS,
                engine.mp_draw.DrawingSpec(color=config.COLOR_CYAN,
                                           thickness=2, circle_radius=3),
                engine.mp_draw.DrawingSpec(color=config.COLOR_WHITE,
                                           thickness=2),
            )

            up = engine.get_finger_status(hand_lms, visual_label)
            finger_state = up
            gesture_name = controller._classify(up)

            center_x = hand_lms.landmark[9].x
            action_msg = controller.perform_actions(up, hand_lms, w, h, center_x)

            frame = viz.draw_action_hud(frame, action_msg)
            if gesture_name == controller.G_VOLUME:
                frame = viz.draw_volume_gauge(frame, controller.accumulated_angle)
            if gesture_name == controller.G_SCROLL:
                frame = viz.draw_scroll_hud(frame, hand_lms, h, w)
            if gesture_name == controller.G_WOLF:
                frame = viz.draw_wolf_effect(frame, hand_lms, w, h)
            if action_msg == "SYSTEM LOCKED":
                frame = viz.draw_lock_warning(frame)

        # FPS
        now = time.time()
        dt  = now - prev_t
        prev_t = now
        inst_fps = 1.0 / dt if dt > 0 else 0.0
        fps_smooth = 0.9 * fps_smooth + 0.1 * inst_fps
        frame = viz.draw_status_bar(frame, fps_smooth,
                                    finger_state, gesture_name)

        # JPEG
        ret, buffer = cv2.imencode(
            ".jpg", frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), 80],
        )
        if not ret:
            continue

        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n"
               + buffer.tobytes() + b"\r\n")


# ---------------------------------------------------------------------
#  ROUTES
# ---------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/status")
def api_status():
    return jsonify({
        "gesture":  controller._last_gesture,
        "fingers":  None,   # canlı durumu istersen frame jen. içinden yayınla
        "platform": sys.platform,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)