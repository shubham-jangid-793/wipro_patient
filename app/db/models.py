from sqlalchemy import Column, Integer, String, Float, JSON, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Patient(Base):
    __tablename__ = "patients"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)
    medical_history_notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reports = relationship("TriageReport", back_populates="patient", cascade="all, delete-orphan")

class TriageReport(Base):
    __tablename__ = "triage_reports"

    id = Column(String, primary_key=True, index=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    triage_level = Column(String, nullable=False)
    confidence_score = Column(Float, nullable=False)
    reasoning = Column(String, nullable=False)
    red_flags = Column(JSON, default=[])
    matched_department = Column(String, nullable=True)
    recommended_action = Column(String, nullable=False)
    estimated_wait_minutes = Column(Integer, default=0)
    capacity_flag = Column(Boolean, default=False)
    next_best_department = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="reports")
