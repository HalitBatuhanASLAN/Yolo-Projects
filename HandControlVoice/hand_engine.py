# hand_engine.py
import mediapipe as mp
import config


class HandEngine:
    """MediaPipe tabanlı el tespit ve parmak durumu analiz motoru."""

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=config.MAX_NUM_HANDS,
            model_complexity=config.MODEL_COMPLEXITY,
            min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
        )

    # ------------------------------------------------------------------
    #  PARMAK DURUMU TESPİTİ
    # ------------------------------------------------------------------
    def get_finger_status(self, hand_lms, handedness_label: str = "Right"):
        """
        Parmak açık(1) / kapalı(0) durumunu döndürür:
        [Başparmak, İşaret, Orta, Yüzük, Serçe]

        Baş parmak için el sağ/sol olmasına göre yön kontrolü yapılır —
        eski sürümde sadece |dx|>0.05 bakılıyordu, o yüzden yumruk halindeyken
        de açık kabul edilebiliyordu. Artık HAND LABEL tabanlı yatay vektör.
        """
        lm = hand_lms.landmark
        fingers = []

        # --- Baş parmak ---
        # Sağ el (aynalanmış görüntüde ekranda sağda) için thumb_tip.x < thumb_ip.x
        # Sol el için tersi. MediaPipe aynalanmış görüntüde 'handedness' ters
        # geleceği için kullanıcı görüntüyü cv2.flip ile çevirdiyse
        # etiket de otomatik tersine döner — bu bize avantaj sağlıyor.
        thumb_tip = lm[4]
        thumb_ip  = lm[3]
        thumb_mcp = lm[2]

        if handedness_label == "Right":
            thumb_open = thumb_tip.x < thumb_ip.x < thumb_mcp.x
        else:  # Left
            thumb_open = thumb_tip.x > thumb_ip.x > thumb_mcp.x

        # Fallback: eğer vektör belirsizse (el döndürülmüşse), eski mantığa düş
        if not thumb_open:
            dx = abs(thumb_tip.x - thumb_mcp.x)
            dy = abs(thumb_tip.y - thumb_mcp.y)
            if dx > 0.08 and dx > dy * 1.2:
                thumb_open = True

        fingers.append(1 if thumb_open else 0)

        # --- Diğer 4 parmak: TIP y < PIP y ise açık ---
        for tip, pip in zip([8, 12, 16, 20], [6, 10, 14, 18]):
            fingers.append(1 if lm[tip].y < lm[pip].y else 0)

        return fingers

    # ------------------------------------------------------------------
    #  FRAME İŞLEME
    # ------------------------------------------------------------------
    def process_frame(self, img_rgb):
        """MediaPipe sonucunu döndürür."""
        # Performans için yazılabilir bayrağı kapatılıyor (MediaPipe kuralı)
        img_rgb.flags.writeable = False
        results = self.hands.process(img_rgb)
        img_rgb.flags.writeable = True
        return results

    def get_handedness_label(self, results, idx: int = 0) -> str:
        """İlgili elin sağ/sol etiketini güvenli şekilde döndürür."""
        try:
            return results.multi_handedness[idx].classification[0].label
        except (AttributeError, IndexError, TypeError):
            return "Right"

    def close(self):
        """Kaynakları serbest bırak."""
        try:
            self.hands.close()
        except Exception:
            pass