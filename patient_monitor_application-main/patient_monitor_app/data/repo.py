from sqlalchemy import select
from .models import User, Patient, Thresholds, VitalReading, AuditLog
from core.auth import verify_password, hash_password
import json
from datetime import datetime

class Repo:
    def __init__(self, Session):
        self.Session = Session

    # Users
    def authenticate(self, username, password):
        with self.Session() as s:
            u = s.execute(select(User).where(User.username==username)).scalar_one_or_none()
            if u and verify_password(password, u.password_hash):
                return {"username": u.username, "role": u.role}
        return None

    def change_password(self, username, new_password):
        with self.Session() as s:
            u = s.execute(select(User).where(User.username==username)).scalar_one_or_none()
            if not u: return False
            u.password_hash = hash_password(new_password)
            s.commit(); return True

    # Patients
    def list_patients(self, include_archived=False, term=""):
        with self.Session() as s:
            q = select(Patient)
            if not include_archived:
                q = q.where(Patient.archived==False)
            if term:
                like = f"%{term}%"
                q = q.where(Patient.name.ilike(like))
            return s.execute(q).scalars().all()

    def add_patient(self, data):
        with self.Session() as s:
            p = Patient(**data)
            s.add(p); s.flush()
            s.add(Thresholds(patient_id=p.id))
            s.commit(); return p

    def update_patient(self, pid, data):
        with self.Session() as s:
            p = s.get(Patient, pid)
            if not p: return False
            for k,v in data.items():
                setattr(p,k,v)
            s.commit(); return True

    def delete_patient(self, pid):
        with self.Session() as s:
            p = s.get(Patient, pid)
            if not p: return False
            s.delete(p); s.commit(); return True

    def toggle_archive(self, pid):
        with self.Session() as s:
            p = s.get(Patient, pid)
            if not p: return None
            p.archived = not p.archived
            s.commit(); return p.archived

    def get_thresholds(self, pid):
        with self.Session() as s:
            return s.execute(select(Thresholds).where(Thresholds.patient_id==pid)).scalar_one_or_none()

    def set_thresholds(self, pid, vals, updated_by="system"):
        with self.Session() as s:
            th = s.execute(select(Thresholds).where(Thresholds.patient_id==pid)).scalar_one_or_none()
            if not th: return False
            for k,v in vals.items(): setattr(th,k,v)
            th.updated_by = updated_by; th.updated_at = datetime.utcnow()
            s.commit(); return True

    # Readings
    def add_reading(self, pid, r):
        with self.Session() as s:
            s.add(VitalReading(patient_id=pid, hr=r['hr'], temp_c=r['temp_c'],
                               spo2_pct=r['spo2_pct'], bp_sys=r['bp_sys'], bp_dia=r['bp_dia']))
            s.commit()

    def list_readings(self, pid, limit=200):
        with self.Session() as s:
            q = select(VitalReading).where(VitalReading.patient_id==pid).order_by(VitalReading.id.desc()).limit(limit)
            return list(reversed(s.execute(q).scalars().all()))

    # Audit
    def audit(self, actor, action, details: dict):
        with self.Session() as s:
            s.add(AuditLog(actor=actor, action=action, details_json=json.dumps(details)))
            s.commit()
