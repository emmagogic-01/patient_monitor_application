import time, json, os
from PySide6 import QtWidgets, QtCore, QtUiTools, QtGui
from ui.dialogs import LoginDialog, PatientFormDialog, ThresholdsDialog, ReasonDialog
from ui.widgets.vitals_chart import VitalsChart
from core.sensors import SensorSimulator
from core.scheduler import HealthChecker
from core.alarms import evaluate
from data.repo import Repo
from data.models import Patient, VitalReading, Thresholds
from sqlalchemy import select
from services.export import export_patient_pdf

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, Session):
        super().__init__()
        self.Session = Session
        self.repo = Repo(Session)
        self.current_user = None
        self.current_patient = None
        self.alarm_disabled_until = 0
        self.alarm_disabled_reason = ""
        self._splitter_sized_once = False  # guard to set sizes after show

        # --- Load .ui at runtime (safe pattern) ---
        loader = QtUiTools.QUiLoader()
        ui_path = os.path.join(os.path.dirname(__file__), "main_window.ui")
        f = QtCore.QFile(ui_path)
        f.open(QtCore.QFile.ReadOnly)
        self._ui_window = loader.load(f, None)  # keep a strong ref on self
        f.close()

        # Extract central widget if top-level is a QMainWindow (it is in our .ui)
        if isinstance(self._ui_window, QtWidgets.QMainWindow):
            central = self._ui_window.findChild(QtWidgets.QWidget, "centralwidget")
            central.setParent(self)  # reparent into THIS window
            self.setCentralWidget(central)
            self.ui = central
        else:
            self.setCentralWidget(self._ui_window)
            self.ui = self._ui_window

        self.setWindowTitle("Patient Monitor")

        # ---- Find children by objectName and rebind for convenience ----
        # Containers
        self.ui.splitter         = self.ui.findChild(QtWidgets.QSplitter,   "splitter")
        self.ui.monitorContainer = self.ui.findChild(QtWidgets.QWidget,     "monitorContainer")
        self.ui.tabWidget        = self.ui.findChild(QtWidgets.QTabWidget,  "tabWidget")

        # Left panel
        self.ui.patientList = self.ui.findChild(QtWidgets.QListView,  "patientList")
        self.ui.searchLine  = self.ui.findChild(QtWidgets.QLineEdit,  "searchLine")
        self.ui.addBtn      = self.ui.findChild(QtWidgets.QPushButton,"addBtn")
        self.ui.editBtn     = self.ui.findChild(QtWidgets.QPushButton,"editBtn")
        self.ui.delBtn      = self.ui.findChild(QtWidgets.QPushButton,"delBtn")
        self.ui.archiveBtn  = self.ui.findChild(QtWidgets.QPushButton,"archiveBtn")

        # Labels & notes
        self.ui.hrLabel   = self.ui.findChild(QtWidgets.QLabel,    "hrLabel")
        self.ui.tempLabel = self.ui.findChild(QtWidgets.QLabel,    "tempLabel")
        self.ui.spo2Label = self.ui.findChild(QtWidgets.QLabel,    "spo2Label")
        self.ui.bpLabel   = self.ui.findChild(QtWidgets.QLabel,    "bpLabel")
        self.ui.notesEdit = self.ui.findChild(QtWidgets.QTextEdit, "notesEdit")

        # Embedded toolbar from .ui (we'll hide it and use a real bottom toolbar)
        self.ui.toolBar = self.ui.findChild(QtWidgets.QToolBar, "toolBar")

        # ---- Make left list visible & sane ----
        self.ui.patientList.setMinimumWidth(260)
        self.ui.patientList.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.ui.splitter.setChildrenCollapsible(False)
        # Sizes applied in showEvent to ensure layout is ready

        # ---- Chart widget into container (reuse existing layout if any) ----
        container_layout = self.ui.monitorContainer.layout()
        if container_layout is None:
            container_layout = QtWidgets.QVBoxLayout(self.ui.monitorContainer)
            container_layout.setContentsMargins(0, 0, 0, 0)
        self.chart = VitalsChart(self.ui.monitorContainer)
        container_layout.addWidget(self.chart)

        # ---- List model ----
        self.patientModel = QtCore.QStringListModel()
        self.ui.patientList.setModel(self.patientModel)

        # ---- Bottom toolbar (our own, not the one from .ui) ----
        if self.ui.toolBar:
            self.ui.toolBar.hide()
        self.toolbar = self.addToolBar("Main")
        self.toolbar.setMovable(False)
        self.addToolBar(QtCore.Qt.BottomToolBarArea, self.toolbar)

        self.actLogin = self.toolbar.addAction("Login", self.on_login)
        self.actLogout = self.toolbar.addAction("Logout", self.on_logout)
        self.toolbar.addSeparator()
        self.actOpen = self.toolbar.addAction("Open", self.on_open_patient)
        self.actThresholds = self.toolbar.addAction("Thresholds", self.on_edit_thresholds)
        self.actDisableAlarms = self.toolbar.addAction("Disable Alarms", self.on_disable_alarms)
        self.actExport = self.toolbar.addAction("Export PDF", self.on_export_pdf)
        self.actRestart = self.toolbar.addAction("Restart", self.on_restart)
        self.actShowAll = self.toolbar.addAction("Show All", self.on_show_all)
        self._set_authenticated(False)

        # Optional convenience: keyboard shortcut to open Login
        self.shortcutLogin = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+L"), self)
        self.shortcutLogin.activated.connect(self.on_login)

        # Left buttons
        self.ui.addBtn.clicked.connect(self.on_add_patient)
        self.ui.editBtn.clicked.connect(self.on_edit_patient)
        self.ui.delBtn.clicked.connect(self.on_delete_patient)
        self.ui.archiveBtn.clicked.connect(self.on_archive_patient)

        self.ui.searchLine.textChanged.connect(self.refresh_patient_list)
        self.ui.patientList.doubleClicked.connect(lambda _: self.on_open_patient())

        # Sensor & health checker
        self.sensor = SensorSimulator()
        self.sensor.reading.connect(self.on_reading)
        self.health = HealthChecker(self.sensor)
        self.health.check.connect(self.on_health_check)
        self.sensor.start()
        self.health.start()

        # Load list
        self.refresh_patient_list()
        self.statusBar().showMessage("Please login (doctor) to edit thresholds.")

    # Ensure splitter sizes are applied after the window is shown
    def showEvent(self, e: QtGui.QShowEvent) -> None:
        super().showEvent(e)
        if not self._splitter_sized_once:
            # left / right widths (adjust if you want a wider left pane)
            self.ui.splitter.setSizes([360, 900])
            self.ui.splitter.setStretchFactor(0, 1)  # left
            self.ui.splitter.setStretchFactor(1, 3)  # right
            self._splitter_sized_once = True

    # --- Auth ---
    def _set_authenticated(self, authed: bool):
        # Disable/enable patient browsing & actions
        to_toggle = [
            self.ui.searchLine, self.ui.patientList,
            self.ui.addBtn, self.ui.editBtn, self.ui.delBtn, self.ui.archiveBtn,
        ]
        for w in to_toggle:
            if w is not None:
                w.setEnabled(authed)

        # Toggle toolbar actions
        actions = [
            self.actOpen, self.actThresholds, self.actDisableAlarms,
            self.actExport, self.actRestart, self.actShowAll
        ]
        for a in actions:
            if a is not None:
                a.setEnabled(authed)

        # Optional: clear current patient view when logging out
        if not authed:
            self.current_patient = None
            self.chart.reset()
            self.ui.hrLabel.setText("HR: -")
            self.ui.tempLabel.setText("Temp: -")
            self.ui.spo2Label.setText("SpO₂: -")
            self.ui.bpLabel.setText("BP: -")
            self.ui.notesEdit.clear()

    def on_login(self):
        dlg = LoginDialog(self)
        if dlg.exec():
            u, p = dlg.values()
            user = self.repo.authenticate(u, p)
            if user:
                self.current_user = user
                self._set_authenticated(True)
                self.statusBar().showMessage(f"Logged in as {u} ({user['role']})")
            else:
                QtWidgets.QMessageBox.warning(self, "Login failed", "Invalid credentials.")

    def on_logout(self):
        self.current_user = None
        self._set_authenticated(False)
        self.statusBar().showMessage("Logged out.")

    # Toolbar helper
    def on_show_all(self):
        self.ui.searchLine.clear()
        self.refresh_patient_list()
        self._auto_select_first()

    # --- Patients ---
    def refresh_patient_list(self):
        term = (self.ui.searchLine.text() or "").strip()
        pts = self.repo.list_patients(term=term)
        self._patients = pts
        self.patientModel.setStringList([p.name for p in pts])
        self._auto_select_first()

    def _auto_select_first(self):
        if getattr(self, "_patients", []):
            self.ui.patientList.setCurrentIndex(self.patientModel.index(0))
        self.statusBar().showMessage(f"{len(getattr(self, '_patients', []))} patient(s) loaded.")

    def _selected_patient(self):
        idx = self.ui.patientList.currentIndex().row()
        if idx < 0 or idx >= len(getattr(self, "_patients", [])): return None
        return self._patients[idx]

    def on_add_patient(self):
        dlg = PatientFormDialog(parent=self)
        if dlg.exec():
            self.repo.add_patient(dlg.values())
            self.refresh_patient_list()

    def on_edit_patient(self):
        p = self._selected_patient()
        if not p: return
        dlg = PatientFormDialog({"name": p.name, "dob": p.dob, "notes": p.notes}, self)
        if dlg.exec():
            self.repo.update_patient(p.id, dlg.values())
            self.refresh_patient_list()

    def on_delete_patient(self):
        p = self._selected_patient()
        if not p: return
        if QtWidgets.QMessageBox.question(self, "Delete", f"Delete {p.name}?")==QtWidgets.QMessageBox.Yes:
            self.repo.delete_patient(p.id)
            self.refresh_patient_list()

    def on_archive_patient(self):
        p = self._selected_patient()
        if not p: return
        state = self.repo.toggle_archive(p.id)
        self.refresh_patient_list()
        QtWidgets.QMessageBox.information(self, "Archive", f"Archived state for {p.name}: {state}")

    def on_open_patient(self):
        if not self.current_user:
            QtWidgets.QMessageBox.information(self, "Login required",
                                              "Please log in to open patient data.")
            return
        p = self._selected_patient()
        if not p:
            return
        self.current_patient = p
        self.chart.reset()
        self.ui.notesEdit.setPlainText(p.notes or "")
        self.statusBar().showMessage(f"Opened patient: {p.name}")

    # --- Thresholds & Alarms ---
    def on_edit_thresholds(self):
        if not self.current_user or self.current_user.get("role") != "doctor":
            QtWidgets.QMessageBox.warning(self, "Restricted", "Only doctors can change thresholds.")
            return
        if not self.current_patient:
            QtWidgets.QMessageBox.information(self, "No patient", "Open a patient first.")
            return
        th = self.repo.get_thresholds(self.current_patient.id)
        dlg = ThresholdsDialog(th, self)
        if dlg.exec():
            self.repo.set_thresholds(self.current_patient.id, dlg.values(), updated_by="doctor")
            self.repo.audit("doctor", "thresholds_updated", {"patient_id": self.current_patient.id})

    def on_disable_alarms(self):
        if not self.current_patient:
            QtWidgets.QMessageBox.information(self, "No patient", "Open a patient first.")
            return
        dlg = ReasonDialog("Disable Alarms — Reason", self)
        if dlg.exec():
            reason = dlg.text()
            mins, ok = QtWidgets.QInputDialog.getInt(self, "Disable duration", "Minutes:", 15, 1, 180, 1)
            if ok:
                self.alarm_disabled_until = time.time() + mins*60
                self.alarm_disabled_reason = reason
                self.repo.audit(self.current_user['username'] if self.current_user else 'user',
                                "alarms_disabled",
                                {"patient_id": self.current_patient.id, "minutes": mins, "reason": reason})
                QtWidgets.QMessageBox.information(self, "Alarms", f"Alarms disabled for {mins} minutes.")

    def _alarms_active(self):
        return time.time() > self.alarm_disabled_until

    # --- Readings flow ---
    def on_reading(self, r: dict):
        if self.current_patient:
            self.chart.append(r)
            self.ui.hrLabel.setText(f"HR: {r['hr']} bpm")
            self.ui.tempLabel.setText(f"Temp: {r['temp_c']} °C")
            self.ui.spo2Label.setText(f"SpO₂: {r['spo2_pct']} %")
            self.ui.bpLabel.setText(f"BP: {r['bp_sys']}/{r['bp_dia']} mmHg")
            self.repo.add_reading(self.current_patient.id, r)
            th = self.repo.get_thresholds(self.current_patient.id)
            if th:
                res = evaluate(r, th)
                if res.is_alarm and self._alarms_active():
                    self._show_alarm(res.flags, r)

    def _show_alarm(self, flags, reading):
        msg = f"ALARM: {', '.join(flags)} out of range"
        self.statusBar().showMessage(msg)
        ret = QtWidgets.QMessageBox.critical(self, "ALARM", msg + "\nDismiss alarm?",
                                             QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        actor = self.current_user['username'] if self.current_user else 'user'
        if ret == QtWidgets.QMessageBox.Yes:
            self.repo.audit(actor, "alarm_dismissed",
                            {"patient_id": self.current_patient.id, "flags": flags, "reading": reading})
        else:
            self.repo.audit(actor, "alarm_shown",
                            {"patient_id": self.current_patient.id, "flags": flags})

    # --- Health check & audit ---
    def on_health_check(self, message: str):
        actor = self.current_user['username'] if self.current_user else 'system'
        self.repo.audit(actor, "sensor_health", {"message": message})

    # --- Export & Restart ---
    def on_export_pdf(self):
        if not self.current_patient:
            QtWidgets.QMessageBox.information(self, "No patient", "Open a patient first.")
            return
        with self.Session() as s:
            p = s.get(Patient, self.current_patient.id)
            vr = s.execute(select(VitalReading).where(VitalReading.patient_id==p.id)
                           .order_by(VitalReading.id.desc())).scalars().first()
            th = s.execute(select(Thresholds).where(Thresholds.patient_id==p.id)).scalar_one_or_none()
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save PDF",
                                                        f"{p.name.replace(' ','_')}.pdf", "PDF Files (*.pdf)")
        if not path: return
        export_patient_pdf(path, p, vr, th)
        QtWidgets.QMessageBox.information(self, "Export", f"Saved: {path}")

    def on_restart(self):
        dlg = ReasonDialog("Restart — Enter Reason", self)
        if dlg.exec():
            reason = dlg.text() or "No reason provided"
            actor = self.current_user['username'] if self.current_user else 'user'
            self.repo.audit(actor, "restart", {"reason": reason})
            QtWidgets.QMessageBox.information(self, "Restart", "Simulating restart (close & re-run the app).")
            QtWidgets.QApplication.quit()
