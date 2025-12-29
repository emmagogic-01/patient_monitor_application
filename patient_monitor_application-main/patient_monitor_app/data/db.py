from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DB_URL = "sqlite:///app.db"

class Base(DeclarativeBase): pass

_engine = create_engine(DB_URL, echo=False, future=True)
_Session = sessionmaker(bind=_engine, autoflush=False, autocommit=False)

def get_session_maker():
    return _Session

def init_db():
    from .models import User, Patient, Thresholds, VitalReading, AuditLog
    Base.metadata.create_all(_engine)
