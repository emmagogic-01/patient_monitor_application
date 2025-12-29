import time
from PySide6 import QtCore

class HealthChecker(QtCore.QObject):
    check = QtCore.Signal(str)  # message for audit

    def __init__(self, sensor, interval_ms=30000, parent=None):
        super().__init__(parent)
        self.sensor = sensor
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(interval_ms)
        self.timer.timeout.connect(self._run)

    def start(self): self.timer.start()
    def stop(self): self.timer.stop()

    def _run(self):
        now = time.time(); last = getattr(self.sensor, "last_ts", 0)
        if now - last > 10:
            self.check.emit(f"Sensor heartbeat stale: {now-last:.1f}s")
        else:
            self.check.emit("Sensor OK")
