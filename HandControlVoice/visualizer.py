# visualizer.py
import cv2
import numpy as np
import config


class HUDVisualizer:
    """Ekrana bilgi, aksiyon ve efekt çizen görsel katman."""

    def __init__(self):
        self.font = cv2.FONT_HERSHEY_SIMPLEX

    # ------------------------------------------------------------------
    def draw_glass_rect(self, img, pt1, pt2, color, alpha=0.5):
        overlay = img.copy()
        cv2.rectangle(overlay, pt1, pt2, color, cv2.FILLED)
        return cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)

    # ------------------------------------------------------------------
    def draw_action_hud(self, img, action_msg):
        if not action_msg:
            return img
        h, w, _ = img.shape
        img = self.draw_glass_rect(
            img, (w // 2 - 220, 20), (w // 2 + 220, 80),
            config.COLOR_BLACK, 0.7,
        )
        cv2.rectangle(
            img, (w // 2 - 220, 20), (w // 2 + 220, 80),
            config.COLOR_CYAN, 1,
        )
        text_size = cv2.getTextSize(action_msg, self.font, 0.8, 2)[0]
        text_x = (w - text_size[0]) // 2
        cv2.putText(
            img, action_msg, (text_x, 60), self.font, 0.8,
            config.COLOR_WHITE, 2, cv2.LINE_AA,
        )

        if "NEXT" in action_msg:
            cv2.putText(img, ">>>", (w // 2 + 230, 60),
                        self.font, 1, config.COLOR_GREEN, 3, cv2.LINE_AA)
        elif "PREV" in action_msg:
            cv2.putText(img, "<<<", (w // 2 - 300, 60),
                        self.font, 1, config.COLOR_RED, 3, cv2.LINE_AA)
        return img

    # ------------------------------------------------------------------
    def draw_volume_gauge(self, img, angle):
        h, w, _ = img.shape
        x, y, bw, bh = w - 60, h // 2 - 100, 25, 200
        img = self.draw_glass_rect(img, (x, y), (x + bw, y + bh),
                                   config.COLOR_BLACK, 0.5)
        fill = int(np.interp(abs(angle), [0, 15], [0, bh]))
        color = config.COLOR_GREEN if angle >= 0 else config.COLOR_RED
        cv2.rectangle(img, (x, y + bh - fill), (x + bw, y + bh),
                      color, cv2.FILLED)
        cv2.rectangle(img, (x, y), (x + bw, y + bh), config.COLOR_CYAN, 1)
        cv2.putText(img, "VOL", (x - 10, y - 20), self.font, 0.6,
                    config.COLOR_WHITE, 1, cv2.LINE_AA)
        return img

    # ------------------------------------------------------------------
    def draw_scroll_hud(self, img, hand_lms, h, w):
        tip = hand_lms.landmark[20]
        cx, cy = int(tip.x * w), int(tip.y * h)
        cv2.circle(img, (cx, cy), 15, config.COLOR_CYAN, 2)
        cv2.line(img, (cx, cy - 30), (cx, cy - 50), config.COLOR_GREEN, 2)
        cv2.line(img, (cx, cy + 30), (cx, cy + 50), config.COLOR_RED, 2)
        # Oklar
        cv2.line(img, (cx - 5, cy - 45), (cx, cy - 50), config.COLOR_GREEN, 2)
        cv2.line(img, (cx + 5, cy - 45), (cx, cy - 50), config.COLOR_GREEN, 2)
        cv2.line(img, (cx - 5, cy + 45), (cx, cy + 50), config.COLOR_RED, 2)
        cv2.line(img, (cx + 5, cy + 45), (cx, cy + 50), config.COLOR_RED, 2)
        return img

    # ------------------------------------------------------------------
    def draw_wolf_effect(self, img, hand_lms, w, h):
        for idx in [8, 20]:
            cx = int(hand_lms.landmark[idx].x * w)
            cy = int(hand_lms.landmark[idx].y * h)
            cv2.circle(img, (cx, cy), 25, config.COLOR_RED, 1)
            cv2.line(img, (cx - 35, cy), (cx + 35, cy), config.COLOR_RED, 1)
            cv2.line(img, (cx, cy - 35), (cx, cy + 35), config.COLOR_RED, 1)
        return img

    # ------------------------------------------------------------------
    def draw_lock_warning(self, img):
        h, w, _ = img.shape
        cv2.rectangle(img, (0, 0), (w, h), config.COLOR_RED, 20)
        cv2.putText(img, "LOCKING SYSTEM...",
                    (w // 2 - 180, h // 2), self.font, 1.2,
                    config.COLOR_WHITE, 3, cv2.LINE_AA)
        return img

    # ------------------------------------------------------------------
    #  YENİ: FPS ve parmak durumu göstergesi
    # ------------------------------------------------------------------
    def draw_status_bar(self, img, fps: float, finger_state=None,
                        gesture_name: str = "IDLE"):
        """Sol üst köşeye durum çubuğu (FPS, parmaklar, aktif jest)."""
        h, w, _ = img.shape
        img = self.draw_glass_rect(img, (10, 10), (260, 95),
                                   config.COLOR_BLACK, 0.55)
        cv2.rectangle(img, (10, 10), (260, 95), config.COLOR_CYAN, 1)

        cv2.putText(img, f"FPS: {fps:4.1f}", (20, 35),
                    self.font, 0.55, config.COLOR_GREEN, 1, cv2.LINE_AA)

        if finger_state is not None:
            state_str = "".join(str(f) for f in finger_state)
            cv2.putText(img, f"HAND: {state_str}", (20, 58),
                        self.font, 0.55, config.COLOR_YELLOW, 1, cv2.LINE_AA)

        cv2.putText(img, f"MODE: {gesture_name}", (20, 82),
                    self.font, 0.55, config.COLOR_CYAN, 1, cv2.LINE_AA)
        return img