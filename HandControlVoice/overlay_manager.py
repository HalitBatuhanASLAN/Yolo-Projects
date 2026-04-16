# overlay_manager.py
"""
Sistem OSD (On-Screen Display) overlay modülü.

Önemli:
- Tkinter mainloop MAIN THREAD'de çalışmalı. Bu modül bir worker thread
  açar ama Windows'ta bile bu *genelde* çalışır; ancak Flask/webview ile
  çakışma riski varsa `enabled=False` ile kapatılabilir.
- `RUN_MODE == "web"` olduğunda otomatik no-op moduna geçer (çakışma olmaz).
"""

import threading
import time
import os
import sys
import config

# Tkinter opsiyonel — yoksa sessizce no-op'a düş
_TK_AVAILABLE = True
try:
    import tkinter as tk
except Exception:
    _TK_AVAILABLE = False


class _NoOpOverlay:
    """Overlay'in kapalı olduğu durumlarda kullanılan stub."""
    active = False
    def show_message(self, message, duration=1.5):
        pass
    def shutdown(self):
        pass


class SystemOverlay:
    def __init__(self):
        self.root = None
        self.label = None
        self.active = False
        self._lock = threading.Lock()
        self._hide_timer = None
        self._started = False

    # ------------------------------------------------------------------
    def setup_gui(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)

        # Windows'ta transparentcolor çalışır, diğerlerinde alpha daha güvenli
        if config.IS_WINDOWS:
            self.root.attributes("-transparentcolor", "black")
            self.root.config(bg="black")
        else:
            try:
                self.root.attributes("-alpha", config.OVERLAY_OPACITY)
            except Exception:
                pass
            self.root.config(bg="black")

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.root.geometry(f"{screen_w}x{screen_h}+0+0")

        self.label = tk.Label(
            self.root, bg="black", fg=config.UI_THEME_COLOR,
            font=("Helvetica", 40, "bold"),
        )
        self.label.pack(expand=True)
        self.root.withdraw()

    # ------------------------------------------------------------------
    def show_message(self, message, duration=1.5):
        """Thread-safe mesaj gösterimi."""
        if self.root is None:
            return
        try:
            self.root.after(0, self._trigger_show, message, duration)
        except RuntimeError:
            # Tkinter kapatılmışsa sessizce geç
            pass

    def _trigger_show(self, message, duration):
        with self._lock:
            try:
                self.label.config(text=message)
                self.root.deiconify()
                self.active = True
                # Önceki timer varsa iptal et
                if self._hide_timer is not None:
                    self._hide_timer.cancel()
                self._hide_timer = threading.Timer(duration, self._hide)
                self._hide_timer.daemon = True
                self._hide_timer.start()
            except Exception:
                pass

    def _hide(self):
        try:
            if self.root:
                self.root.after(0, self.root.withdraw)
            self.active = False
        except Exception:
            pass

    def shutdown(self):
        try:
            if self._hide_timer:
                self._hide_timer.cancel()
            if self.root:
                self.root.after(0, self.root.destroy)
        except Exception:
            pass

    def run(self):
        try:
            self.setup_gui()
            self._started = True
            self.root.mainloop()
        except Exception as e:
            print(f"[Overlay] GUI hata: {e}", file=sys.stderr)


# ---------------------------------------------------------------------
#  SINGLETON — mod'a göre aktif/pasif karar ver
# ---------------------------------------------------------------------
def _build_overlay():
    # Web modunda OSD kapalı (Flask/webview ile çakışmasın)
    if getattr(config, "RUN_MODE", "desktop") == "web":
        return _NoOpOverlay()

    # Tkinter yok veya DISPLAY yoksa (headless Linux) no-op
    if not _TK_AVAILABLE:
        return _NoOpOverlay()
    if config.IS_LINUX and not os.environ.get("DISPLAY"):
        return _NoOpOverlay()

    instance = SystemOverlay()
    t = threading.Thread(target=instance.run, daemon=True)
    t.start()
    # GUI'nin ayağa kalkması için kısa bekleme
    for _ in range(20):
        if instance._started:
            break
        time.sleep(0.05)
    return instance


overlay = _build_overlay()