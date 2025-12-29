from PySide6 import QtWidgets, QtCore

class LoginDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Login")
        layout = QtWidgets.QFormLayout(self)
        self.user = QtWidgets.QLineEdit()
        self.pwd = QtWidgets.QLineEdit(); self.pwd.setEchoMode(QtWidgets.QLineEdit.Password)
        layout.addRow("Username", self.user); layout.addRow("Password", self.pwd)
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept); box.rejected.connect(self.reject)
        layout.addRow(box)
    def values(self): return self.user.text().strip(), self.pwd.text()

class PatientFormDialog(QtWidgets.QDialog):
    def __init__(self, data=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Patient")
        layout = QtWidgets.QFormLayout(self)
        self.name = QtWidgets.QLineEdit(); self.dob = QtWidgets.QLineEdit(); self.notes = QtWidgets.QPlainTextEdit()
        if data: self.name.setText(data.get("name","")); self.dob.setText(data.get("dob","")); self.notes.setPlainText(data.get("notes",""))
        layout.addRow("Name", self.name); layout.addRow("DOB (YYYY-MM-DD)", self.dob); layout.addRow("Notes", self.notes)
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept); box.rejected.connect(self.reject); layout.addRow(box)
    def values(self): return {"name": self.name.text().strip(), "dob": self.dob.text().strip(), "notes": self.notes.toPlainText().strip()}

class ThresholdsDialog(QtWidgets.QDialog):
    def __init__(self, th=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Thresholds")
        layout = QtWidgets.QFormLayout(self)
        def spind(v): s=QtWidgets.QDoubleSpinBox(); s.setRange(-999,999); s.setDecimals(1); s.setValue(v); return s
        def spin(v): s=QtWidgets.QSpinBox(); s.setRange(0,400); s.setValue(v); return s
        self.hr_min = spin(th.hr_min if th else 50); self.hr_max = spin(th.hr_max if th else 110)
        self.temp_min = spind(th.temp_min if th else 36.0); self.temp_max = spind(th.temp_max if th else 38.5)
        self.spo2_min = spin(th.spo2_min if th else 94)
        self.bp_sys_min = spin(th.bp_sys_min if th else 90); self.bp_sys_max = spin(th.bp_sys_max if th else 140)
        self.bp_dia_min = spin(th.bp_dia_min if th else 60); self.bp_dia_max = spin(th.bp_dia_max if th else 90)
        layout.addRow("HR min", self.hr_min); layout.addRow("HR max", self.hr_max)
        layout.addRow("Temp min", self.temp_min); layout.addRow("Temp max", self.temp_max)
        layout.addRow("SpO2 min", self.spo2_min)
        layout.addRow("BP sys min", self.bp_sys_min); layout.addRow("BP sys max", self.bp_sys_max)
        layout.addRow("BP dia min", self.bp_dia_min); layout.addRow("BP dia max", self.bp_dia_max)
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept); box.rejected.connect(self.reject); layout.addRow(box)
    def values(self):
        return dict(hr_min=self.hr_min.value(), hr_max=self.hr_max.value(),
                    temp_min=self.temp_min.value(), temp_max=self.temp_max.value(),
                    spo2_min=self.spo2_min.value(),
                    bp_sys_min=self.bp_sys_min.value(), bp_sys_max=self.bp_sys_max.value(),
                    bp_dia_min=self.bp_dia_min.value(), bp_dia_max=self.bp_dia_max.value())

class ReasonDialog(QtWidgets.QDialog):
    def __init__(self, title="Reason", parent=None):
        super().__init__(parent); self.setWindowTitle(title)
        layout = QtWidgets.QVBoxLayout(self); self.edit = QtWidgets.QPlainTextEdit(); layout.addWidget(self.edit)
        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept); box.rejected.connect(self.reject); layout.addWidget(box)
    def text(self): return self.edit.toPlainText().strip()
