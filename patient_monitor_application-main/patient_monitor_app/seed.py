from datetime import datetime, timedelta
import random
from sqlalchemy import select

from data.models import User, Patient, Thresholds, VitalReading
from core.auth import hash_password

def _get_or_create_patient(s, name, dob, notes):
    p = s.execute(select(Patient).where(Patient.name == name)).scalar_one_or_none()
    if p:
        # update notes/dob if not set
        if not p.dob:
            p.dob = dob
        if (notes and (not p.notes)):
            p.notes = notes
        return p
    p = Patient(name=name, dob=dob, notes=notes, archived=False)
    s.add(p)
    s.flush()
    # default thresholds
    s.add(Thresholds(
        patient_id=p.id,
        hr_min=50, hr_max=110,
        temp_min=36.0, temp_max=38.2,
        spo2_min=94,
        bp_sys_min=90, bp_sys_max=140,
        bp_dia_min=60, bp_dia_max=90,
        updated_by="system"
    ))
    return p

def _maybe_tweak_thresholds_for_condition(s, pid, cond):
    th = s.execute(select(Thresholds).where(Thresholds.patient_id == pid)).scalar_one_or_none()
    if not th:
        return
    # Gentle tweaks by condition (totally optional)
    if cond == "hypertension":
        th.bp_sys_max = 150
        th.bp_dia_max = 95
    elif cond == "athlete":
        th.hr_min = 45
        th.hr_max = 105
    elif cond == "copd":
        th.spo2_min = 92
    elif cond == "fever_prone":
        th.temp_max = 38.5
    th.updated_by = "seed"
    th.updated_at = datetime.utcnow()
    s.flush()

def _profile_baseline(cond):
    # mean, stdev tuples for hr, temp_c, spo2_pct, bp_sys, bp_dia
    profiles = {
        "normal":       ((75,5),  (36.8,0.2), (97,1),  (120,8), (80,5)),
        "hypertension": ((78,6),  (36.9,0.2), (97,1),  (135,10),(88,6)),
        "athlete":      ((58,4),  (36.6,0.2), (98,1),  (115,7), (72,4)),
        "copd":         ((80,6),  (36.9,0.2), (94,2),  (122,8), (82,5)),
        "fever_prone":  ((82,7),  (37.3,0.4), (96,1),  (118,8), (78,5)),
        "anxious":      ((88,8),  (36.9,0.2), (97,1),  (125,9), (84,6)),
        "hypotension":  ((72,5),  (36.7,0.2), (97,1),  (105,7), (68,5)),
        "pregnancy":    ((82,6),  (36.9,0.2), (97,1),  (118,8), (78,5)),
        "elderly":      ((72,6),  (36.7,0.2), (96,1),  (128,9), (84,6)),
        "post_op":      ((78,6),  (37.0,0.3), (96,1),  (122,8), (80,5)),
    }
    return profiles.get(cond, profiles["normal"])

def _gen_reading(ts, cond):
    (hr_m, hr_s), (t_m, t_s), (o_m, o_s), (sys_m, sys_s), (dia_m, dia_s) = _profile_baseline(cond)
    # clamp helpers
    def iclamp(x, lo, hi): return max(lo, min(hi, int(round(x))))
    def fclamp(x, lo, hi): return max(lo, min(hi, round(x,1)))
    return dict(
        ts=ts,
        hr=iclamp(random.gauss(hr_m, hr_s), 35, 180),
        temp_c=fclamp(random.gauss(t_m, t_s), 35.5, 40.5),
        spo2_pct=iclamp(random.gauss(o_m, o_s), 85, 100),
        bp_sys=iclamp(random.gauss(sys_m, sys_s), 80, 200),
        bp_dia=iclamp(random.gauss(dia_m, dia_s), 40, 120),
    )

def _backfill_history(s, pid, cond, minutes=120):
    # Skip if there is already history
    exists = s.execute(
        select(VitalReading.id).where(VitalReading.patient_id == pid).limit(1)
    ).first()
    if exists:
        return
    end = datetime.utcnow()
    start = end - timedelta(minutes=minutes)
    ts = start
    rows = []
    while ts <= end:
        r = _gen_reading(ts, cond)
        rows.append(VitalReading(
            patient_id=pid,
            ts=r["ts"], hr=r["hr"], temp_c=r["temp_c"],
            spo2_pct=r["spo2_pct"], bp_sys=r["bp_sys"], bp_dia=r["bp_dia"]
        ))
        ts += timedelta(minutes=1)
    s.add_all(rows)

def seed_defaults(Session):
    """Seeds admin + 10 sample patients with 2 hours of history each (if not present)."""
    patients = [
        # name, dob, condition, notes
        ("John Doe",        "1980-01-01", "normal",
         "Routine checkups. Exercises 3x/week. No known allergies."),
        ("Linda Smith",      "1992-07-15", "fever_prone",
         "Occasional low-grade fevers. Monitor temperature swings."),
        ("Michael Chen",    "1974-03-22", "hypertension",
         "On ACE inhibitor. Check BP trends morning/evening."),
        ("Priya Patel",     "1987-11-02", "athlete",
         "Marathon runner. Lower resting HR expected."),
        ("Ava Thompson",    "2000-05-30", "anxious",
         "Anxiety history; transient HR spikes correlate with stress."),
        ("Diego Martinez",  "1966-09-18", "copd",
         "Mild COPD. SpO₂ occasionally dips; assess with symptoms."),
        ("Noah Williams",   "1995-12-09", "hypotension",
         "Occasional dizziness when standing quickly."),
        ("Sofia Rossi",     "1990-04-11", "pregnancy",
         "2nd trimester. Slight HR ↑ and BP ↓ are normal."),
        ("Ethan Johnson",   "1948-08-05", "elderly",
         "Fall risk flagged last year. Watch BP variability."),
        ("Mia Kowalski",    "1983-02-14", "post_op",
         "Day 3 post-op. Monitor temp & HR for signs of infection."),
    ]

    with Session() as s:
        # admin user
        admin = s.execute(select(User).where(User.username == "admin")).scalar_one_or_none()
        if not admin:
            s.add(User(username="admin", password_hash=hash_password("admin123"), role="doctor"))

        # patients + thresholds + backfill readings
        created = 0
        for name, dob, cond, notes in patients:
            p = _get_or_create_patient(s, name, dob, notes)
            _maybe_tweak_thresholds_for_condition(s, p.id, cond)
            _backfill_history(s, p.id, cond, minutes=120)
            created += 1

        s.commit()
        print(f"Seed complete. Patients processed: {created}")
