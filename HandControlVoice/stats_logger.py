# stats_logger.py
"""
Jest kullanım istatistiklerini JSON olarak kaydeder.
Sessions arasında birikir — hangi jestleri en çok kullandığını görürsün.
"""

import json
import os
import time
import threading
from datetime import datetime, date

STATS_FILE = "usage_stats.json"


class StatsLogger:
    def __init__(self, path: str = STATS_FILE):
        self.path = path
        self._lock = threading.Lock()
        self._data = self._load()
        self._session_start = time.time()
        self._session_count = 0

    # ------------------------------------------------------------------
    def _load(self):
        if not os.path.exists(self.path):
            return {
                "total_gestures":   0,
                "total_sessions":   0,
                "total_runtime_s":  0,
                "per_gesture":      {},
                "per_day":          {},
                "created":          datetime.now().isoformat(),
            }
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"total_gestures": 0, "total_sessions": 0,
                    "total_runtime_s": 0, "per_gesture": {}, "per_day": {}}

    def _save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Stats] Kaydetme hatası: {e}")

    # ------------------------------------------------------------------
    def log(self, gesture: str):
        """Bir jest tetiklendiğinde çağır."""
        if not gesture or gesture in ("NONE", "IDLE"):
            return
        with self._lock:
            self._data["total_gestures"] = self._data.get("total_gestures", 0) + 1
            self._session_count += 1

            pg = self._data.setdefault("per_gesture", {})
            pg[gesture] = pg.get(gesture, 0) + 1

            today = date.today().isoformat()
            pd = self._data.setdefault("per_day", {})
            pd[today] = pd.get(today, 0) + 1

    def start_session(self):
        with self._lock:
            self._data["total_sessions"] = self._data.get("total_sessions", 0) + 1
            self._session_start = time.time()
            self._session_count = 0

    def end_session(self):
        with self._lock:
            runtime = time.time() - self._session_start
            self._data["total_runtime_s"] = \
                self._data.get("total_runtime_s", 0) + int(runtime)
            self._save()
            return {
                "duration_s":     int(runtime),
                "gestures_used":  self._session_count,
            }

    # ------------------------------------------------------------------
    def summary(self) -> str:
        d = self._data
        total = d.get("total_gestures", 0)
        hrs = d.get("total_runtime_s", 0) / 3600
        lines = [
            "=" * 50,
            "  🐺 WOLF HAND CONTROLLER - USAGE STATS",
            "=" * 50,
            f"  Total sessions : {d.get('total_sessions', 0)}",
            f"  Total gestures : {total}",
            f"  Total runtime  : {hrs:.2f} hours",
            "",
            "  Top gestures:",
        ]
        pg = d.get("per_gesture", {})
        for name, cnt in sorted(pg.items(), key=lambda x: -x[1])[:10]:
            pct = (cnt / total * 100) if total else 0
            bar = "█" * int(pct / 3)
            lines.append(f"    {name:<15} {cnt:>5}  {bar} {pct:.1f}%")
        lines.append("=" * 50)
        return "\n".join(lines)

    def reset(self):
        with self._lock:
            self._data = {"total_gestures": 0, "total_sessions": 0,
                          "total_runtime_s": 0, "per_gesture": {},
                          "per_day": {}}
            self._save()


# Singleton
stats = StatsLogger()


# ---------------------------------------------------------------------
if __name__ == "__main__":
    # python stats_logger.py -> özet yazdırır
    print(stats.summary())