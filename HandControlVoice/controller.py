# controller.py
import time
import math
import sys
from collections import deque

import pyautogui

import config
from overlay_manager import overlay

# Windows-only ctypes (güvenli import)
if config.IS_WINDOWS:
    import ctypes

# pyautogui güvenlik - ekran köşesi fail-safe'i kapat (scroll sırasında can sıkıcı)
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0


class ActionController:
    """Parmak durumu -> sistem aksiyonu köprüsü. Jest stabilizasyonu dahil."""

    # Gesture kimlikleri (sabit)
    G_NONE     = "NONE"
    G_LOCK     = "LOCK"
    G_SCROLL   = "SCROLL"
    G_WOLF     = "WOLF"
    G_TAB      = "TAB"
    G_ALT_TAB  = "ALT_TAB"
    G_TRACK    = "TRACK"
    G_VOLUME   = "VOLUME"

    def __init__(self):
        # Swipe / açı takip kuyrukları
        self.pts          = deque(maxlen=config.PTS_LEN)
        self.track_pts    = deque(maxlen=config.TRACK_PTS_LEN)
        self.tab_pts      = deque(maxlen=config.TAB_PTS_LEN)
        self.alt_tab_pts  = deque(maxlen=config.ALT_TAB_PTS_LEN)

        # Durum
        self.accumulated_angle = 0.0
        self.prev_angle        = None
        self.prev_y            = None
        self.scroll_velocity   = 0.0   # smoothing

        # Jest başına son aksiyon zamanı (ayrı ayrı cooldown)
        self.last_action_time = {
            self.G_LOCK:    0.0,
            self.G_WOLF:    0.0,
            self.G_TAB:     0.0,
            self.G_ALT_TAB: 0.0,
            self.G_TRACK:   0.0,
        }

        # Jest stabilitesi — peş peşe aynı jest X kare görülmeli
        self._last_gesture     = None
        self._stability_count  = 0

    # ==================================================================
    #  YARDIMCI — JEST KİMLİĞİ & STABİLİZASYON
    # ==================================================================
    @staticmethod
    def _classify(up):
        if up == [1, 0, 0, 0, 1]:                              return ActionController.G_LOCK
        if up == [0, 0, 0, 0, 1]:                              return ActionController.G_SCROLL
        if up[1] == 1 and up[4] == 1 and up[2] == 0 and up[3] == 0:
            return ActionController.G_WOLF
        if up == [1, 1, 1, 0, 0]:                              return ActionController.G_TAB
        if up == [0, 1, 1, 1, 1]:                              return ActionController.G_ALT_TAB
        if up == [1, 1, 1, 1, 1]:                              return ActionController.G_TRACK
        if up == [0, 1, 0, 0, 0]:                              return ActionController.G_VOLUME
        return ActionController.G_NONE

    def _is_stable(self, gesture):
        """Gürültü engeli: aynı jest N kare üst üste gelmeliyse True."""
        if gesture == self._last_gesture:
            self._stability_count += 1
        else:
            self._last_gesture = gesture
            self._stability_count = 1
        return self._stability_count >= config.GESTURE_STABILITY_FRAMES

    def _cooldown_ok(self, key, cooldown, now):
        if now - self.last_action_time.get(key, 0.0) >= cooldown:
            self.last_action_time[key] = now
            return True
        return False

    def _reset_motion_buffers(self):
        """Jest değişince tüm hareket tamponlarını temizle."""
        self.pts.clear()
        self.track_pts.clear()
        self.tab_pts.clear()
        self.alt_tab_pts.clear()
        self.prev_angle = None
        self.accumulated_angle = 0.0
        self.prev_y = None
        self.scroll_velocity = 0.0

    # ==================================================================
    #  ANA AKSİYON ROUTER
    # ==================================================================
    def perform_actions(self, up, hand_lms, w, h, center_x):
        now = time.time()
        gesture = self._classify(up)

        # Jest değiştiyse hareket tamponlarını temizle (karışmasın)
        if gesture != self._last_gesture:
            self._reset_motion_buffers()

        # VOLUME ve SCROLL "akıcı" olmalı, stabilite sayımı beklemesin;
        # ama diğer aksiyonlar stabilite ister.
        needs_stability = gesture not in (self.G_VOLUME, self.G_SCROLL, self.G_NONE)
        stable = self._is_stable(gesture)
        if needs_stability and not stable:
            return None

        # --- 1. WINDOWS LOCK ---------------------------------------
        if gesture == self.G_LOCK:
            if self._cooldown_ok(self.G_LOCK, config.COOLDOWN_LOCK, now):
                overlay.show_message("🔒 SYSTEM LOCKED", duration=2.0)
                self._lock_workstation()
                return "SYSTEM LOCKED"

        # --- 2. SMART SCROLL (serçe) -------------------------------
        elif gesture == self.G_SCROLL:
            return self._do_scroll(hand_lms)

        # --- 3. MEDIA TOGGLE (wolf) --------------------------------
        elif gesture == self.G_WOLF:
            if self._cooldown_ok(self.G_WOLF, config.COOLDOWN_MEDIA, now):
                pyautogui.press("playpause")
                overlay.show_message("🐺 MEDIA PLAY/PAUSE", duration=1.5)
                return "MEDIA TOGGLE"

        # --- 4. TAB SWIPE (3 parmak) -------------------------------
        elif gesture == self.G_TAB:
            return self._do_swipe(
                self.tab_pts, center_x, now,
                key=self.G_TAB, cooldown=config.COOLDOWN_TAB,
                action_right=lambda: (pyautogui.hotkey("ctrl", "tab"),
                                      overlay.show_message("📑 NEXT TAB"), "TAB NEXT"),
                action_left=lambda:  (pyautogui.hotkey("ctrl", "shift", "tab"),
                                      overlay.show_message("📑 PREV TAB"), "TAB PREV"),
            )

        # --- 5. ALT+TAB (4 parmak) ---------------------------------
        elif gesture == self.G_ALT_TAB:
            return self._do_swipe(
                self.alt_tab_pts, center_x, now,
                key=self.G_ALT_TAB, cooldown=config.COOLDOWN_ALT_TAB,
                action_right=lambda: (pyautogui.hotkey("alt", "tab"),
                                      overlay.show_message("🪟 SWITCH APP"), "APP NEXT"),
                action_left=lambda:  (pyautogui.hotkey("alt", "shift", "tab"),
                                      overlay.show_message("🪟 SWITCH APP"), "APP PREV"),
            )

        # --- 6. TRACK SWIPE (5 parmak) -----------------------------
        elif gesture == self.G_TRACK:
            return self._do_swipe(
                self.track_pts, center_x, now,
                key=self.G_TRACK, cooldown=config.COOLDOWN_TRACK,
                action_right=lambda: (pyautogui.press("nexttrack"),
                                      overlay.show_message("🎵 NEXT TRACK"), "TRACK NEXT"),
                action_left=lambda:  (pyautogui.press("prevtrack"),
                                      overlay.show_message("🎵 PREV TRACK"), "TRACK PREV"),
            )

        # --- 7. VOLUME (işaret parmağı) ----------------------------
        elif gesture == self.G_VOLUME:
            return self._do_volume(hand_lms, w, h)

        # --- IDLE ---------------------------------------------------
        return None

    # ==================================================================
    #  AKSİYON HELPER'LARI
    # ==================================================================
    def _lock_workstation(self):
        """Platform-aware ekran kilitleme."""
        try:
            if config.IS_WINDOWS:
                ctypes.windll.user32.LockWorkStation()
            elif config.IS_MAC:
                import subprocess
                subprocess.Popen(
                    ["/System/Library/CoreServices/Menu Extras/User.menu/"
                     "Contents/Resources/CGSession", "-suspend"]
                )
            elif config.IS_LINUX:
                import subprocess
                # GNOME / KDE / Cinnamon sırayla dene
                for cmd in (
                    ["loginctl", "lock-session"],
                    ["gnome-screensaver-command", "--lock"],
                    ["xdg-screensaver", "lock"],
                ):
                    try:
                        subprocess.Popen(cmd)
                        break
                    except FileNotFoundError:
                        continue
        except Exception as e:
            print(f"[Lock] Hata: {e}", file=sys.stderr)

    def _do_scroll(self, hand_lms):
        current_y = hand_lms.landmark[20].y
        if self.prev_y is not None:
            dy = current_y - self.prev_y

            # Deadzone — çok küçük hareket = titreme, yok say
            if abs(dy) < config.SCROLL_DEADZONE:
                self.prev_y = current_y
                return "SCROLLING"

            # Hedef hız
            target = -dy * 1000 * config.SCROLL_SENSITIVITY / 10
            # Exponential smoothing — sarsıntıyı yumuşat
            self.scroll_velocity = (
                config.SCROLL_SMOOTHING * self.scroll_velocity
                + (1 - config.SCROLL_SMOOTHING) * target
            )
            scroll_amount = int(self.scroll_velocity)
            if scroll_amount != 0:
                pyautogui.scroll(scroll_amount)

        self.prev_y = current_y
        return "SCROLLING"

    def _do_swipe(self, buf, center_x, now, key, cooldown,
                  action_right, action_left):
        buf.append(center_x)
        if len(buf) < buf.maxlen:
            return None
        diff_x = buf[-1] - buf[0]
        if abs(diff_x) < config.SWIPE_THRESHOLD:
            return None
        if not self._cooldown_ok(key, cooldown, now):
            return None

        if diff_x > 0:
            _, _, msg = action_right()
        else:
            _, _, msg = action_left()
        buf.clear()
        return msg

    def _do_volume(self, hand_lms, w, h):
        cx = int(hand_lms.landmark[8].x * w)
        cy = int(hand_lms.landmark[8].y * h)
        self.pts.append((cx, cy))

        if len(self.pts) <= 10:
            return "VOLUME MODE"

        x_avg = sum(p[0] for p in self.pts) / len(self.pts)
        y_avg = sum(p[1] for p in self.pts) / len(self.pts)

        # Yarıçap çok küçükse el "duruyor" demektir — açı gürültüsünü önle
        r = math.hypot(cx - x_avg, cy - y_avg)
        if r < 8:
            return "VOLUME MODE"

        current_angle = math.degrees(math.atan2(cy - y_avg, cx - x_avg))

        if self.prev_angle is not None:
            diff = current_angle - self.prev_angle
            # Wrap-around düzeltmesi
            if diff > 180:  diff -= 360
            if diff < -180: diff += 360
            self.accumulated_angle += diff

            if self.accumulated_angle > config.ANGLE_THRESHOLD:
                pyautogui.press("volumeup")
                self.accumulated_angle = 0.0
            elif self.accumulated_angle < -config.ANGLE_THRESHOLD:
                pyautogui.press("volumedown")
                self.accumulated_angle = 0.0

        self.prev_angle = current_angle
        return "VOLUME MODE"