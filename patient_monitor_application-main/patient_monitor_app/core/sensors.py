import random, time
from PySide6 import QtCore

class SensorSimulator(QtCore.QObject):
    reading = QtCore.Signal(dict)   # emits {'ts': float, ...}
    heartbeat = QtCore.Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.setInterval(1500)  # 1.5s
        self.last_ts = time.time()

    def start(self): self.timer.start()
    def stop(self): self.timer.stop()

    def _tick(self):
        now = time.time(); self.last_ts = now
        r = {
            'ts': now,
            'hr': int(random.gauss(75, 5)),
            'temp_c': round(random.gauss(36.8, 0.2), 1),
            'spo2_pct': int(max(90, min(100, random.gauss(97, 1)))),
            'bp_sys': int(random.gauss(120, 8)),
            'bp_dia': int(random.gauss(80, 5)),
        }
        self.reading.emit(r); self.heartbeat.emit(now)
