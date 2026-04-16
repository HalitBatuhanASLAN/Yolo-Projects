# config.py
import platform

# ====== PLATFORM ======
IS_WINDOWS = platform.system() == "Windows"
IS_MAC     = platform.system() == "Darwin"
IS_LINUX   = platform.system() == "Linux"

# ====== MEDIAPIPE ======
MIN_DETECTION_CONFIDENCE = 0.75
MIN_TRACKING_CONFIDENCE  = 0.75
MAX_NUM_HANDS            = 1
MODEL_COMPLEXITY         = 0   # 0 = en hızlı, 1 = dengeli. Düşük FPS'de 0 kalsın.

# ====== KAMERA ======
CAM_INDEX      = 0
CAM_WIDTH      = 1280
CAM_HEIGHT     = 720
CAM_WIDTH_WEB  = 960      # Flask için biraz düşürdük (performans)
CAM_HEIGHT_WEB = 540
CAM_FPS        = 30

# ====== JEST KONTROLÜ ======
# Her jest için AYRI cooldown (saniye). Hızlı jestler düşük, ağır jestler yüksek.
COOLDOWN_DEFAULT  = 1.0
COOLDOWN_LOCK     = 3.0   # Yanlışlıkla kilitlenmesin
COOLDOWN_MEDIA    = 1.2
COOLDOWN_TAB      = 0.6
COOLDOWN_ALT_TAB  = 0.8
COOLDOWN_TRACK    = 1.0

# Eski tek cooldown (geri uyumluluk için bırakıldı)
COOLDOWN = 1.8

SWIPE_THRESHOLD = 0.12    # Normalleştirilmiş koordinatlarda min kayma
ANGLE_THRESHOLD = 18      # Ses tık hassasiyeti (derece)

# ====== BUFFER / DEQUE ======
PTS_LEN         = 12
TRACK_PTS_LEN   = 10
TAB_PTS_LEN     = 10
ALT_TAB_PTS_LEN = 10

# ====== SCROLL ======
SCROLL_SENSITIVITY = 35       # Büyüdükçe hızlanır
SCROLL_DEADZONE    = 0.006    # Bu eşik altı hareket yok sayılır (jitter engeli)
SCROLL_SMOOTHING   = 0.6      # 0=ham, 1=çok yumuşak (exponential smoothing)

# ====== JEST TETİKLEME İSTİKRARI ======
# Jest kabul edilmeden önce kaç ardışık kare aynı parmak durumunu görmeliyiz
GESTURE_STABILITY_FRAMES = 3

# ====== RENKLER (BGR) ======
COLOR_CYAN    = (255, 255, 0)
COLOR_MAGENTA = (255, 0, 255)
COLOR_GREEN   = (0, 255, 0)
COLOR_RED     = (0, 0, 255)
COLOR_YELLOW  = (0, 255, 255)
COLOR_WHITE   = (255, 255, 255)
COLOR_BLACK   = (0, 0, 0)
COLOR_GRAY    = (100, 100, 100)

# ====== HUD ======
BAR_HEIGHT = 200
BAR_WIDTH  = 25
BAR_X      = 50
BAR_Y      = 150

# ====== OVERLAY (OSD) ======
OVERLAY_OPACITY  = 0.85
OVERLAY_DURATION = 1.2
UI_THEME_COLOR   = "#00FFFF"

# ====== ÇALIŞMA MODU ======
# "desktop" = main.py ile doğrudan OpenCV penceresi + sistem overlay
# "web"     = app.py / launcher.py ile tarayıcıda — overlay otomatik DEVRE DIŞI
RUN_MODE = "desktop"