# main.py
import os
import sys
import time
import cv2

import config
config.RUN_MODE = "desktop"

from hand_engine import HandEngine
from controller import ActionController
from visualizer import HUDVisualizer


def draw_angle_debug(img, angles, fingers):
    """Her parmağın açısını ve durumunu ekrana yazar — debug için."""
    h, w = img.shape[:2]
    y0 = h - 180
    cv2.rectangle(img, (w - 270, y0 - 10), (w - 10, h - 10), (0, 0, 0), -1)
    cv2.rectangle(img, (w - 270, y0 - 10), (w - 10, h - 10), (0, 255, 255), 1)
    cv2.putText(img, "FINGER ANGLES", (w - 260, y0 + 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    names = ["thumb", "index", "middle", "ring", "pinky"]
    for i, name in enumerate(names):
        angle = angles.get(name, 0)
        state = fingers[i] if i < len(fingers) else 0
        color = (0, 255, 0) if state == 1 else (0, 0, 255)
        text = f"{name:<7} {angle:5.1f}° [{state}]"
        cv2.putText(img, text, (w - 260, y0 + 35 + i * 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    return img


def main():
    backend = cv2.CAP_DSHOW if config.IS_WINDOWS else 0
    cap = cv2.VideoCapture(config.CAM_INDEX, backend)
    if not cap.isOpened():
        print("❌ Kamera açılamadı.", file=sys.stderr)
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS,          config.CAM_FPS)

    engine     = HandEngine()
    controller = ActionController()
    viz        = HUDVisualizer()

    debug_mode = config.DEBUG_SHOW_ANGLES

    print("─" * 60)
    print(" 🐺 WOLF HAND CONTROLLER v2  —  HASSAS MOD")
    print("─" * 60)
    print(" q/ESC = çıkış   |   r = sıfırla   |   d = debug aç/kapat")
    print(" +/-  = stabilite kare sayısı      |   t = overlay test")
    print("─" * 60)

    prev_t = time.time()
    fps_smooth = 0.0

    try:
        while True:
            success, img = cap.read()
            if not success:
                break

            img = cv2.flip(img, 1)
            h, w, _ = img.shape
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = engine.process_frame(img_rgb)

            finger_state = None
            gesture_name = "IDLE"
            action_msg   = None
            angles       = {}

            if results.multi_hand_landmarks:
                hand_lms = results.multi_hand_landmarks[0]
                hand_label   = engine.get_handedness_label(results, 0)
                visual_label = "Left" if hand_label == "Right" else "Right"

                engine.mp_draw.draw_landmarks(
                    img, hand_lms, engine.mp_hands.HAND_CONNECTIONS,
                    engine.mp_draw.DrawingSpec(color=config.COLOR_CYAN,
                                               thickness=2, circle_radius=3),
                    engine.mp_draw.DrawingSpec(color=config.COLOR_WHITE,
                                               thickness=2),
                )

                up = engine.get_finger_status(hand_lms, visual_label)
                finger_state = up
                gesture_name = controller._classify(up)

                if debug_mode:
                    angles = engine.get_finger_angles(hand_lms)

                center_x = hand_lms.landmark[9].x
                action_msg = controller.perform_actions(up, hand_lms, w, h, center_x)

                img = viz.draw_action_hud(img, action_msg)

                if gesture_name == controller.G_VOLUME:
                    img = viz.draw_volume_gauge(img, controller.accumulated_angle)
                if gesture_name == controller.G_SCROLL:
                    img = viz.draw_scroll_hud(img, hand_lms, h, w)
                if gesture_name == controller.G_WOLF:
                    img = viz.draw_wolf_effect(img, hand_lms, w, h)
                if action_msg == "SYSTEM LOCKED":
                    img = viz.draw_lock_warning(img)

            # FPS
            now = time.time()
            dt = now - prev_t
            prev_t = now
            inst = 1.0 / dt if dt > 0 else 0.0
            fps_smooth = 0.9 * fps_smooth + 0.1 * inst

            img = viz.draw_status_bar(img, fps_smooth,
                                      finger_state, gesture_name)

            if debug_mode and angles:
                img = draw_angle_debug(img, angles, finger_state or [0]*5)
                # Parametreler de görünsün
                cv2.putText(img, f"Stability: {config.GESTURE_STABILITY_FRAMES}",
                            (10, h - 50), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (255, 255, 0), 1)
                cv2.putText(img,
                            f"MinCutoff: {config.SMOOTH_MIN_CUTOFF}  Beta: {config.SMOOTH_BETA}",
                            (10, h - 30), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, (255, 255, 0), 1)

            cv2.imshow("Wolf Hand Controller v2", img)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            elif key == ord("r"):
                controller._reset_motion_buffers()
                engine.reset_state()
                print("🔄 Sıfırlandı.")
            elif key == ord("d"):
                debug_mode = not debug_mode
                print(f"🔧 Debug: {'AÇIK' if debug_mode else 'KAPALI'}")
            elif key == ord("+") or key == ord("="):
                config.GESTURE_STABILITY_FRAMES = min(6,
                    config.GESTURE_STABILITY_FRAMES + 1)
                print(f"⬆ Stability: {config.GESTURE_STABILITY_FRAMES}")
            elif key == ord("-") or key == ord("_"):
                config.GESTURE_STABILITY_FRAMES = max(1,
                    config.GESTURE_STABILITY_FRAMES - 1)
                print(f"⬇ Stability: {config.GESTURE_STABILITY_FRAMES}")
            elif key == ord("t"):
                from overlay_manager import overlay
                overlay.show_message("✅ OVERLAY TEST", duration=1.5)

    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        cv2.destroyAllWindows()
        engine.close()
        try:
            from overlay_manager import overlay
            overlay.shutdown()
        except Exception:
            pass
        print("👋 Kapatıldı.")


if __name__ == "__main__":
    main()
'''
.\venv\Scripts\activate
'''