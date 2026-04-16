# calibration.py
"""
Kullanıcıya özel kalibrasyon aracı.

- Kamerayı test eder.
- Her parmak pozisyonunu (yumruk, tek işaret, ikili, üçlü, dörtlü, açık el)
  ayrı ayrı doğrular.
- Sonucu user_config.json'a kaydeder — hand_engine bu değerleri okuyabilir.

Çalıştır:  python calibration.py
"""

import json
import sys
import time

import cv2

import config
config.RUN_MODE = "desktop"

from hand_engine import HandEngine


USER_CONFIG = "user_config.json"


STEPS = [
    ("FIST",        [0, 0, 0, 0, 0], "Yumruk yapın"),
    ("INDEX",       [0, 1, 0, 0, 0], "Sadece isaret parmagi yukari"),
    ("PINKY",       [0, 0, 0, 0, 1], "Sadece serce parmagi yukari"),
    ("WOLF",        [0, 1, 0, 0, 1], "Wolf: isaret + serce"),
    ("THREE",       [1, 1, 1, 0, 0], "Bas + isaret + orta"),
    ("FOUR",        [0, 1, 1, 1, 1], "Bas kapali, 4 parmak acik"),
    ("OPEN_HAND",   [1, 1, 1, 1, 1], "Tum parmaklar acik"),
    ("LOCK",        [1, 0, 0, 0, 1], "Bas + serce"),
]


def _draw_instructions(img, step_idx, step_name, expected, got, ok_count, need):
    h, w = img.shape[:2]
    # Üst panel
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (w, 110), (0, 0, 0), -1)
    img = cv2.addWeighted(overlay, 0.75, img, 0.25, 0)

    cv2.putText(img, f"CALIBRATION [{step_idx+1}/{len(STEPS)}]",
                (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, step_name,
                (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.0,
                (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img, f"Progress: {ok_count}/{need}",
                (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (0, 255, 0), 1, cv2.LINE_AA)

    # Alt panel — beklenen ve alınan parmak durumu
    exp_str = "".join(str(v) for v in expected)
    got_str = "".join(str(v) for v in got) if got else "-----"
    color = (0, 255, 0) if got == expected else (0, 0, 255)
    cv2.putText(img, f"EXPECTED: {exp_str}",
                (20, h - 55), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (200, 200, 200), 1, cv2.LINE_AA)
    cv2.putText(img, f"DETECTED: {got_str}",
                (20, h - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                color, 2, cv2.LINE_AA)
    cv2.putText(img, "ESC = iptal",
                (w - 180, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (150, 150, 150), 1, cv2.LINE_AA)
    return img


def run():
    backend = cv2.CAP_DSHOW if config.IS_WINDOWS else 0
    cap = cv2.VideoCapture(config.CAM_INDEX, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)

    if not cap.isOpened():
        print("❌ Kamera açılamadı.")
        sys.exit(1)

    engine = HandEngine()

    results_map = {}
    need_confirm = 20  # Ardışık bu kadar doğru kare → kabul

    print("─" * 50)
    print(" 🎯  KALIBRASYON BASLADI")
    print(" Her adimda ekrandaki parmak pozisyonunu yapin.")
    print(" ESC ile iptal edebilirsiniz.")
    print("─" * 50)

    try:
        for idx, (name, expected, instruction) in enumerate(STEPS):
            ok_count = 0
            start = time.time()

            while True:
                success, img = cap.read()
                if not success:
                    continue
                img = cv2.flip(img, 1)
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                res = engine.process_frame(rgb)

                got = None
                if res.multi_hand_landmarks:
                    hand_lms = res.multi_hand_landmarks[0]
                    label = engine.get_handedness_label(res, 0)
                    visual_label = "Left" if label == "Right" else "Right"
                    got = engine.get_finger_status(hand_lms, visual_label)
                    engine.mp_draw.draw_landmarks(
                        img, hand_lms,
                        engine.mp_hands.HAND_CONNECTIONS,
                    )

                if got == expected:
                    ok_count += 1
                else:
                    ok_count = max(0, ok_count - 1)  # yanlış olursa sayac düşsün

                img = _draw_instructions(img, idx, instruction,
                                         expected, got, ok_count, need_confirm)
                cv2.imshow("Wolf Calibration", img)

                key = cv2.waitKey(1) & 0xFF
                if key == 27:  # ESC
                    print("⚠️  Kalibrasyon iptal edildi.")
                    return

                if ok_count >= need_confirm:
                    elapsed = time.time() - start
                    results_map[name] = {
                        "expected":       expected,
                        "time_to_match":  round(elapsed, 2),
                        "status":         "OK",
                    }
                    print(f"  ✅ {name}  ({elapsed:.1f}s)")
                    break

                # 30s sonra bu adımı "zor" olarak işaretle ve geç
                if time.time() - start > 30:
                    results_map[name] = {
                        "expected": expected, "status": "TIMEOUT",
                    }
                    print(f"  ⚠️  {name}: timeout")
                    break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        engine.close()

    # Sonucu kaydet
    with open(USER_CONFIG, "w", encoding="utf-8") as f:
        json.dump({
            "version":     1,
            "timestamp":   time.time(),
            "steps":       results_map,
        }, f, indent=2, ensure_ascii=False)

    ok = sum(1 for v in results_map.values() if v["status"] == "OK")
    total = len(STEPS)
    print("─" * 50)
    print(f" 📊 {ok}/{total} adım başarılı → {USER_CONFIG} kaydedildi.")
    print("─" * 50)


if __name__ == "__main__":
    run()