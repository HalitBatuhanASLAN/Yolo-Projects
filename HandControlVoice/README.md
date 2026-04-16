# 🐺 Wolf Hand Controller

Kameranla elini gösterip bilgisayarı jestlerle kontrol et. MediaPipe + OpenCV tabanlı.

## ✋ Jestler (Default Profile)

| Jest | Parmaklar (baş·işaret·orta·yüzük·serçe) | Aksiyon |
|------|------------------------------------------|---------|
| Tek işaret | `0·1·0·0·0` | 🔊 Ses (daire çiz) |
| Serçe | `0·0·0·0·1` | 📜 Scroll (yukarı/aşağı) |
| Wolf 🐺 | `0·1·0·0·1` | ⏯ Play/Pause |
| Üç parmak | `1·1·1·0·0` | 📑 Tab geçişi (swipe) |
| Dört parmak | `0·1·1·1·1` | 🪟 Alt+Tab (swipe) |
| Açık el | `1·1·1·1·1` | 🎵 Track ileri/geri (swipe) |
| Başparmak + Serçe | `1·0·0·0·1` | 🔒 Ekran kilidi |

## 🚀 Kurulum

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## ▶️ Çalıştırma

**Kolay yol** (menülü): `run.bat` üzerine çift tıkla.

**Manuel:**
```bash
python main.py       # Masaüstü OpenCV modu (önerilen)
python app.py        # Tarayıcı modu (http://127.0.0.1:5000)
python launcher.py   # Masaüstü app (webview)
python tray_app.py   # Arkaplan tray modu
python calibration.py  # İlk açılışta kalibrasyon
```

## 📦 .exe Build

```bash
build.bat
# veya
pyinstaller launcher.spec --noconfirm
```

## 🎨 Modüller

- `config.py` — Tüm eşik ve ayarlar
- `hand_engine.py` — MediaPipe sarmalayıcı
- `controller.py` — Jest → aksiyon köprüsü
- `visualizer.py` — Ekran HUD'u
- `overlay_manager.py` — Sistem geneli OSD (Tkinter)
- `gesture_profiles.py` — Çoklu senaryo profilleri
- `stats_logger.py` — Kullanım istatistikleri
- `sound_feedback.py` — Sesli bip
- `calibration.py` — İlk açılış kalibrasyonu
- `tray_app.py` — Sistem tepsisi modu

## ⚙️ Ayarlar

`config.py` içinde hassasiyet ayarları:
- `SCROLL_SENSITIVITY` — scroll hızı
- `ANGLE_THRESHOLD` — ses tık eşiği
- `COOLDOWN_*` — jest başına bekleme süresi
- `GESTURE_STABILITY_FRAMES` — yanlış tetikleme toleransı

## 🐛 Sorun Giderme

**Kamera açılmıyor:** Zoom/Teams/Discord kapatın, başka uygulama kameraya erişiyor olabilir.

**Jestler tetiklenmiyor:** `GESTURE_STABILITY_FRAMES` değerini 2'ye düşürün.

**Çok hızlı tetikliyor:** `COOLDOWN_*` değerlerini artırın.

**FPS düşük:** `config.py` içinde `CAM_WIDTH/HEIGHT` değerlerini düşürün veya `MODEL_COMPLEXITY = 0` tutun.

## 📄 Lisans
Kişisel kullanım için.