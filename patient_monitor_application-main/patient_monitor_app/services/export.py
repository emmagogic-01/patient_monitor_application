from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from datetime import datetime

def export_patient_pdf(path, patient, latest_reading, thresholds):
    c = canvas.Canvas(path, pagesize=letter)
    w, h = letter
    y = h - 72
    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, y, f"Patient Summary: {patient.name}"); y -= 24
    c.setFont("Helvetica", 12)
    c.drawString(72, y, f"DOB: {patient.dob}  |  Archived: {patient.archived}"); y -= 18
    c.drawString(72, y, f"Generated: {datetime.utcnow().isoformat()}Z"); y -= 24

    c.setFont("Helvetica-Bold", 14); c.drawString(72, y, "Latest Reading"); y -= 18
    c.setFont("Helvetica", 12)
    if latest_reading:
        c.drawString(72, y, f"HR: {latest_reading.hr} bpm"); y -= 16
        c.drawString(72, y, f"Temp: {latest_reading.temp_c} °C"); y -= 16
        c.drawString(72, y, f"SpO2: {latest_reading.spo2_pct}%"); y -= 16
        c.drawString(72, y, f"BP: {latest_reading.bp_sys}/{latest_reading.bp_dia} mmHg"); y -= 20
    else:
        c.drawString(72, y, "No readings yet."); y -= 20

    c.setFont("Helvetica-Bold", 14); c.drawString(72, y, "Thresholds"); y -= 18
    c.setFont("Helvetica", 12)
    c.drawString(72, y, f"HR: {thresholds.hr_min}–{thresholds.hr_max}"); y -= 16
    c.drawString(72, y, f"Temp: {thresholds.temp_min}–{thresholds.temp_max} °C"); y -= 16
    c.drawString(72, y, f"SpO2 ≥ {thresholds.spo2_min}%"); y -= 16
    c.drawString(72, y, f"BP sys: {thresholds.bp_sys_min}–{thresholds.bp_sys_max}"); y -= 16
    c.drawString(72, y, f"BP dia: {thresholds.bp_dia_min}–{thresholds.bp_dia_max}"); y -= 24

    c.setFont("Helvetica-Bold", 14); c.drawString(72, y, "Notes"); y -= 18
    c.setFont("Helvetica", 12)
    for line in (patient.notes or "").splitlines():
        c.drawString(72, y, line[:90]); y -= 14
        if y < 72: c.showPage(); y = h - 72
    c.save()
