from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, LargeBinary, Text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from .db import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="nurse")

class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    dob: Mapped[str] = mapped_column(String(10), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)

class Thresholds(Base):
    __tablename__ = "thresholds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)
    hr_min: Mapped[int] = mapped_column(Integer, default=50)
    hr_max: Mapped[int] = mapped_column(Integer, default=110)
    temp_min: Mapped[float] = mapped_column(Float, default=36.0)
    temp_max: Mapped[float] = mapped_column(Float, default=38.5)
    spo2_min: Mapped[int] = mapped_column(Integer, default=94)
    bp_sys_min: Mapped[int] = mapped_column(Integer, default=90)
    bp_sys_max: Mapped[int] = mapped_column(Integer, default=140)
    bp_dia_min: Mapped[int] = mapped_column(Integer, default=60)
    bp_dia_max: Mapped[int] = mapped_column(Integer, default=90)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class VitalReading(Base):
    __tablename__ = "vital_readings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    hr: Mapped[int] = mapped_column(Integer)
    temp_c: Mapped[float] = mapped_column(Float)
    spo2_pct: Mapped[int] = mapped_column(Integer)
    bp_sys: Mapped[int] = mapped_column(Integer)
    bp_dia: Mapped[int] = mapped_column(Integer)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    actor: Mapped[str] = mapped_column(String(50), default="system")
    action: Mapped[str] = mapped_column(String(50))
    details_json: Mapped[str] = mapped_column(Text, default="{}")
