from PySide6 import QtWidgets
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class VitalsChart(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.fig = Figure()
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111)
        self.hr_line, = self.ax.plot([], [], label="HR")
        self.temp_line, = self.ax.plot([], [], label="Temp (°C)")
        self.spo2_line, = self.ax.plot([], [], label="SpO2 (%)")
        self.bp_line, = self.ax.plot([], [], label="BP sys")
        self.ax.legend(loc="upper left")
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.canvas)
        self.max_points = 60
        self.reset()

    def reset(self):
        self.t, self.hr, self.temp, self.spo2, self.bp = [], [], [], [], []

    def append(self, reading):
        ts = reading['ts']
        self.t.append(ts); self.hr.append(reading['hr'])
        self.temp.append(reading['temp_c']); self.spo2.append(reading['spo2_pct'])
        self.bp.append(reading['bp_sys'])
        self.t = self.t[-self.max_points:]; self.hr = self.hr[-self.max_points:]
        self.temp = self.temp[-self.max_points:]; self.spo2 = self.spo2[-self.max_points:]
        self.bp = self.bp[-self.max_points:]
        self.hr_line.set_data(self.t, self.hr)
        self.temp_line.set_data(self.t, self.temp)
        self.spo2_line.set_data(self.t, self.spo2)
        self.bp_line.set_data(self.t, self.bp)
        self.ax.relim(); self.ax.autoscale_view()
        self.canvas.draw_idle()
