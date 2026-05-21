import pytest
from app.services.red_flag_engine import RedFlagEngine
from app.services.department_matcher import DepartmentMatcher
from app.models.schemas import PatientInput, TriageLevel

def test_cardiac_red_flag():
    patient = PatientInput(
        patient_name="Test Patient",
        age=50,
        gender="Male",
        symptoms=["chest pain", "shortness of breath"]
    )
    level, flags = RedFlagEngine.check_red_flags(patient)
    assert level == TriageLevel.EMERGENCY
    assert "CARDIAC_EVENT_RISK" in flags

def test_pediatric_fever_red_flag():
    patient = PatientInput(
        patient_name="Baby Test",
        age=5,
        gender="Female",
        symptoms=["fever 40C"]
    )
    level, flags = RedFlagEngine.check_red_flags(patient)
    assert level == TriageLevel.URGENT
    assert "PEDIATRIC_HIGH_FEVER" in flags

def test_stroke_red_flag():
    patient = PatientInput(
        patient_name="Stroke Test",
        age=70,
        gender="Male",
        symptoms=["face drooping", "speech difficulty"]
    )
    level, flags = RedFlagEngine.check_red_flags(patient)
    assert level == TriageLevel.EMERGENCY
    assert "STROKE_RISK" in flags

def test_department_matching_routing():
    # Emergency level should route to Emergency Department or Cardiology
    best_dept, cap_flag, fallback = DepartmentMatcher.find_best_department(
        TriageLevel.EMERGENCY, ["chest pain"]
    )
    assert "Cardiology" in best_dept["name"]
    assert best_dept["available_slots"] > 0
    assert cap_flag is False

def test_capacity_fallback():
    # Mental Health has 0 slots
    # But wait, we need to simulate a case where Mental Health is the best match
    # Mental Health accepts URGENT and STANDARD.
    # If we have "mental" symptoms and URGENT level.
    best_dept, cap_flag, fallback = DepartmentMatcher.find_best_department(
        TriageLevel.URGENT, ["anxiety"]
    )
    assert "Mental Health" in best_dept["name"]
    assert cap_flag is True
    assert fallback is not None
    assert fallback["available_slots"] > 0
    assert fallback["department_id"] != best_dept["department_id"]
