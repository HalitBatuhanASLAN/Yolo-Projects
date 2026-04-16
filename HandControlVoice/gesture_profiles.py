# gesture_profiles.py
"""
Farklı senaryolar için jest profilleri.
Her profil: finger_pattern -> action (callable) eşlemesi tanımlar.

Kullanım:
    from gesture_profiles import ProfileManager
    pm = ProfileManager()
    pm.switch("media")       # profil değiştir
    action = pm.get_action([0,1,0,0,0])
    if action: action()
"""

import pyautogui
import config

# ---------------------------------------------------------------------
#  ORTAK EYLEM FONKSİYONLARI
# ---------------------------------------------------------------------
def _volume_up():     pyautogui.press("volumeup")
def _volume_down():   pyautogui.press("volumedown")
def _mute():          pyautogui.press("volumemute")
def _play_pause():    pyautogui.press("playpause")
def _next_track():    pyautogui.press("nexttrack")
def _prev_track():    pyautogui.press("prevtrack")
def _tab_next():      pyautogui.hotkey("ctrl", "tab")
def _tab_prev():      pyautogui.hotkey("ctrl", "shift", "tab")
def _alt_tab():       pyautogui.hotkey("alt", "tab")
def _win_tab():       pyautogui.hotkey("win", "tab")
def _ws_right():      pyautogui.hotkey("ctrl", "win", "right")
def _ws_left():       pyautogui.hotkey("ctrl", "win", "left")
def _minimize_all():  pyautogui.hotkey("win", "d")
def _fullscreen():    pyautogui.press("f")
def _fwd_5s():        pyautogui.press("right")
def _back_5s():       pyautogui.press("left")
def _slide_next():    pyautogui.press("right")
def _slide_prev():    pyautogui.press("left")
def _slide_start():   pyautogui.press("f5")
def _slide_end():     pyautogui.press("escape")
def _zoom_in():       pyautogui.hotkey("ctrl", "+")
def _zoom_out():      pyautogui.hotkey("ctrl", "-")
def _save():          pyautogui.hotkey("ctrl", "s")
def _undo():          pyautogui.hotkey("ctrl", "z")
def _redo():          pyautogui.hotkey("ctrl", "y")
def _copy():          pyautogui.hotkey("ctrl", "c")
def _paste():         pyautogui.hotkey("ctrl", "v")


# Finger pattern tuple olmalı — list hash alınamıyor
def _p(l): return tuple(l)


# ---------------------------------------------------------------------
#  PROFİLLER
# ---------------------------------------------------------------------
PROFILES = {
    # ------ DEFAULT ------
    "default": {
        "name":        "🏠 DEFAULT",
        "description": "Genel kullanım - mevcut jestler",
        "actions": {
            _p([0,1,0,0,0]): ("VOLUME MODE", None),     # controller'da özel
            _p([0,0,0,0,1]): ("SCROLL",      None),     # controller'da özel
            _p([1,1,1,0,0]): ("NEXT TAB",    _tab_next),
            _p([0,1,1,1,1]): ("ALT+TAB",     _alt_tab),
            _p([1,1,1,1,1]): ("MEDIA TRACK", None),     # swipe ile çözülür
        },
    },

    # ------ MEDIA (YouTube/Netflix) ------
    "media": {
        "name":        "🎬 MEDIA",
        "description": "Video oynatma kontrolü",
        "actions": {
            _p([0,1,0,0,0]): ("VOLUME MODE", None),
            _p([0,1,1,0,0]): ("PLAY/PAUSE",  _play_pause),
            _p([1,1,0,0,0]): ("FORWARD +5s", _fwd_5s),
            _p([1,0,0,0,1]): ("BACK -5s",    _back_5s),
            _p([0,0,0,0,1]): ("SCROLL",      None),
            _p([1,1,1,1,1]): ("FULLSCREEN",  _fullscreen),
            _p([0,1,1,1,1]): ("MUTE",        _mute),
        },
    },

    # ------ PRESENTATION (PowerPoint / Slides) ------
    "presentation": {
        "name":        "📊 PRESENTATION",
        "description": "Sunum modu",
        "actions": {
            _p([0,1,0,0,0]): ("NEXT SLIDE",  _slide_next),
            _p([0,0,0,0,1]): ("PREV SLIDE",  _slide_prev),
            _p([1,1,1,1,1]): ("START F5",    _slide_start),
            _p([0,1,1,0,0]): ("END SHOW",    _slide_end),
            _p([1,1,0,0,0]): ("ZOOM IN",     _zoom_in),
            _p([0,0,0,1,1]): ("ZOOM OUT",    _zoom_out),
        },
    },

    # ------ CODING (VS Code / editor) ------
    "coding": {
        "name":        "💻 CODING",
        "description": "Geliştirici modu",
        "actions": {
            _p([1,1,0,0,0]): ("UNDO",        _undo),
            _p([1,1,1,0,0]): ("REDO",        _redo),
            _p([0,1,1,0,0]): ("SAVE",        _save),
            _p([0,1,1,1,1]): ("COPY",        _copy),
            _p([1,1,1,1,1]): ("PASTE",       _paste),
            _p([0,0,0,0,1]): ("SCROLL",      None),
        },
    },

    # ------ WINDOW MANAGEMENT ------
    "windows": {
        "name":        "🪟 WINDOWS",
        "description": "Pencere yönetimi",
        "actions": {
            _p([0,1,1,1,1]): ("ALT+TAB",       _alt_tab),
            _p([1,1,1,1,1]): ("SHOW DESKTOP",  _minimize_all),
            _p([1,1,0,0,0]): ("WS RIGHT",      _ws_right),
            _p([1,0,0,0,1]): ("WS LEFT",       _ws_left),
            _p([0,1,1,0,0]): ("TASK VIEW",     _win_tab),
        },
    },
}


# ---------------------------------------------------------------------
#  PROFIL YÖNETİCİSİ
# ---------------------------------------------------------------------
class ProfileManager:
    def __init__(self, initial="default"):
        self._current = initial if initial in PROFILES else "default"

    @property
    def current(self):
        return self._current

    @property
    def info(self):
        return PROFILES[self._current]

    def switch(self, name):
        if name in PROFILES:
            self._current = name
            return True
        return False

    def next_profile(self):
        keys = list(PROFILES.keys())
        i = keys.index(self._current)
        self._current = keys[(i + 1) % len(keys)]
        return self._current

    def get_action(self, finger_pattern):
        """finger_pattern -> (label, callable|None). Yoksa None döndürür."""
        key = tuple(finger_pattern)
        return PROFILES[self._current]["actions"].get(key)

    def list_profiles(self):
        return [(k, v["name"], v["description"]) for k, v in PROFILES.items()]