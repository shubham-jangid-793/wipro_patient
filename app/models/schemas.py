from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import datetime

class TriageLevel(str, Enum):
    EMERGENCY = "EMERGENCY"
    URGENT = "URGENT"
    STANDARD = "STANDARD"
    SELF_CARE = "SELF_CARE"

class PatientInput(BaseModel):
    patient_name: str
    age: int
    gender: str
    symptoms: List[str] = Field(..., min_length=1)
    medical_history_notes: Optional[str] = None

class PatientUpdate(BaseModel):
    patient_name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    medical_history_notes: Optional[str] = None

class PatientResponse(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    medical_history_notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TriageReport(BaseModel):
    patient_id: str
    patient_name: str
    triage_level: TriageLevel
    confidence_score: float
    reasoning: str
    red_flags: List[str]
    matched_department: Optional[str]
    recommended_action: str
    estimated_wait_minutes: int
    capacity_flag: bool
    next_best_department: Optional[str] = None

    class Config:
        from_attributes = True
