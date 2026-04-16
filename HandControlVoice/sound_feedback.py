# sound_feedback.py
"""
Jest tetiklendiğinde kısa bip sesi.
Windows'ta winsound kullanır, diğer platformlarda sessizce geçer.
Global olarak enabled/disabled edilebilir.
"""

import sys
import threading
import config

_WINSOUND = False
if config.IS_WINDOWS:
    try:
        import winsound
        _WINSOUND = True
    except Exception:
        pass


class SoundFeedback:
    # Farklı jestler için farklı frekans/süre (Hz, ms)
    TONES = {
        "success":  (880, 80),
        "action":   (660, 60),
        "warning":  (440, 120),
        "lock":     (220, 200),
        "switch":   (990, 50),
        "error":    (220, 300),
    }

    def __init__(self, enabled: bool = True):
        self.enabled = enabled and _WINSOUND

    def play(self, kind: str = "action"):
        if not self.enabled:
            return
        freq, dur = self.TONES.get(kind, self.TONES["action"])
        # Arka planda çal ki ana thread kilitlenmesin
        threading.Thread(
            target=self._beep, args=(freq, dur), daemon=True
        ).start()

    def _beep(self, freq, dur):
        try:
            winsound.Beep(freq, dur)
        except Exception:
            pass

    def toggle(self):
        self.enabled = not self.enabled and _WINSOUND
        return self.enabled


sound = SoundFeedback(enabled=True)