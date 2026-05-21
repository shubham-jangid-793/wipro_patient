import uuid
import json
from datetime import datetime
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.schemas import PatientInput, TriageReport, TriageLevel
from app.db.models import TriageReport as TriageReportModel, Patient as PatientModel
from app.services.red_flag_engine import RedFlagEngine
from app.services.llm_service import LLMService
from app.services.department_matcher import DepartmentMatcher
from app.utils.exceptions import ReportNotFoundError, PatientAlreadyExistsError
import logging

logger = logging.getLogger(__name__)

class TriageService:
    def __init__(self):
        self.red_flag_engine = RedFlagEngine()
        self.llm_service = LLMService()
        self.department_matcher = DepartmentMatcher()

    async def core_triage_flow(self, db: AsyncSession, patient: PatientInput) -> TriageReport:
        # Check if patient name already exists for "Patient already present" logic
        existing_patient = await db.execute(select(PatientModel).where(PatientModel.name == patient.patient_name))
        if existing_patient.scalar_one_or_none():
            raise PatientAlreadyExistsError(patient.patient_name)

        # 1. Create Patient in DB first
        db_patient = PatientModel(
            id=str(uuid.uuid4()),
            name=patient.patient_name,
            age=patient.age,
            gender=patient.gender,
            medical_history_notes=patient.medical_history_notes
        )
        db.add(db_patient)
        
        # HIPAA-Conscious Audit Log: Request Started
        # Using pseudonymous patient_id and ignoring PII like name/age/history
        logger.info(f"AUDIT LOG - Request: Triage initiated for patient_id={db_patient.id}")
        
        # 2. Check Red Flags (Safety Override)
        override_level, red_flags = self.red_flag_engine.check_red_flags(patient)
        
        triage_level = None
        confidence_score = 1.0
        reasoning = "Safety override based on critical clinical indicators."

        if override_level:
            triage_level = override_level
        else:
            # 3. LLM Assessment
            llm_result = await self.llm_service.assess_triage(patient)
            triage_level = TriageLevel(llm_result["triage_level"])
            confidence_score = llm_result["confidence_score"]
            reasoning = llm_result["reasoning"]

        # 4. Department Matching
        best_dept, capacity_flag, fallback_dept = self.department_matcher.find_best_department(
            triage_level, patient.symptoms
        )

        # 5. Build and Save Triage Report
        report_id = str(uuid.uuid4())
        db_report = TriageReportModel(
            id=report_id,
            patient_id=db_patient.id,
            triage_level=triage_level.value,
            confidence_score=confidence_score,
            reasoning=reasoning,
            red_flags=red_flags,
            matched_department=best_dept["name"] if best_dept else "None",
            recommended_action=self._get_recommended_action(triage_level),
            estimated_wait_minutes=best_dept["estimated_wait_minutes"] if best_dept else 0,
            capacity_flag=capacity_flag,
            next_best_department=fallback_dept["name"] if fallback_dept else None
        )
        db.add(db_report)
        
        await db.commit()
        await db.refresh(db_report)

        # HIPAA-Conscious Audit Log: Response Completed
        logger.info(f"AUDIT LOG - Response: Triage completed for patient_id={db_patient.id} | triage_level={triage_level.value} | department={db_report.matched_department}")

        return TriageReport(
            patient_id=db_report.id, # Using report ID as requested in some contexts, or patient ID
            patient_name=db_patient.name,
            triage_level=triage_level,
            confidence_score=confidence_score,
            reasoning=reasoning,
            red_flags=red_flags,
            matched_department=db_report.matched_department,
            recommended_action=db_report.recommended_action,
            estimated_wait_minutes=db_report.estimated_wait_minutes,
            capacity_flag=db_report.capacity_flag,
            next_best_department=db_report.next_best_department
        )

    async def core_triage_flow_stream(self, db: AsyncSession, patient: PatientInput):
        # 1. Create Patient in DB first
        existing_patient = await db.execute(select(PatientModel).where(PatientModel.name == patient.patient_name))
        if existing_patient.scalar_one_or_none():
            yield 'data: {"error": "Patient completely already exists"}\n\n'
            return

        db_patient = PatientModel(
            id=str(uuid.uuid4()),
            name=patient.patient_name,
            age=patient.age,
            gender=patient.gender,
            medical_history_notes=patient.medical_history_notes
        )
        db.add(db_patient)
        
        logger.info(f"AUDIT LOG - Stream Request: Triage initiated for patient_id={db_patient.id}")
        
        # 2. Check Red Flags (Safety Override)
        override_level, red_flags = self.red_flag_engine.check_red_flags(patient)
        
        if override_level:
            # Immediate response
            triage_level = override_level
            confidence_score = 1.0
            reasoning = "Safety override based on critical clinical indicators."
            yield f'data: {{"reasoning_chunk": "{reasoning}"}}\n\n'
            
            best_dept, capacity_flag, fallback_dept = self.department_matcher.find_best_department(triage_level, patient.symptoms)
        else:
            final_res = None
            async for sse_event in self.llm_service.assess_triage_stream(patient):
                yield sse_event # Yield chunks right back to client
                if sse_event.startswith('data: {"complete":'):
                    final_res = json.loads(sse_event[19:-3]) # decode completed JSON payload
            
            if final_res:
                triage_level = TriageLevel(final_res.get("triage_level", TriageLevel.STANDARD))
                confidence_score = final_res.get("confidence_score", 0.5)
                reasoning = final_res.get("reasoning", "Assessment completed.")
            else:
                triage_level = TriageLevel.STANDARD
                confidence_score = 0.5
                reasoning = "Fallback assessment."
            
            best_dept, capacity_flag, fallback_dept = self.department_matcher.find_best_department(triage_level, patient.symptoms)

        # Build and Save Triage Report
        report_id = str(uuid.uuid4())
        db_report = TriageReportModel(
            id=report_id,
            patient_id=db_patient.id,
            triage_level=triage_level.value,
            confidence_score=confidence_score,
            reasoning=reasoning,
            red_flags=red_flags,
            matched_department=best_dept["name"] if best_dept else "None",
            recommended_action=self._get_recommended_action(triage_level),
            estimated_wait_minutes=best_dept["estimated_wait_minutes"] if best_dept else 0,
            capacity_flag=capacity_flag,
            next_best_department=fallback_dept["name"] if fallback_dept else None
        )
        db.add(db_report)
        
        await db.commit()
        await db.refresh(db_report)

        logger.info(f"AUDIT LOG - Stream Response: Triage completed for patient_id={db_patient.id} | triage_level={triage_level.value} | department={db_report.matched_department}")

        if override_level: # Output complete event if it was an override
            out = {
                "triage_level": triage_level.value,
                "confidence_score": confidence_score,
                "reasoning": reasoning
            }
            yield f'data: {{"complete": {json.dumps(out)}}}\n\n'

        final_ui_payload = {
            "patient_id": db_report.id,
            "patient_name": db_patient.name,
            "triage_level": triage_level.value,
            "confidence_score": confidence_score,
            "reasoning": reasoning,
            "red_flags": red_flags,
            "matched_department": db_report.matched_department,
            "recommended_action": db_report.recommended_action,
            "estimated_wait_minutes": db_report.estimated_wait_minutes,
            "capacity_flag": db_report.capacity_flag,
            "next_best_department": db_report.next_best_department
        }
        yield f'data: {{"final_report": {json.dumps(final_ui_payload)}}}\n\n'

    def _get_recommended_action(self, level: TriageLevel) -> str:
        actions = {
            TriageLevel.EMERGENCY: "Immediate transfer to critical care. Call for rapid response team.",
            TriageLevel.URGENT: "Clinical assessment within 30 minutes. Monitor vital signs.",
            TriageLevel.STANDARD: "Physician assessment as available. Proceed to waiting area.",
            TriageLevel.SELF_CARE: "Home monitor and routine follow-up with PCP if symptoms persist."
        }
        return actions.get(level, "See a doctor.")

    async def get_report(self, db: AsyncSession, patient_id: str) -> TriageReport:
        # Search by patient ID or report ID? Let's search by report ID or linked patient ID
        result = await db.execute(select(TriageReportModel).where(TriageReportModel.patient_id == patient_id))
        report = result.scalar_one_or_none()
        if not report:
            # Try searching by report ID
            result = await db.execute(select(TriageReportModel).where(TriageReportModel.id == patient_id))
            report = result.scalar_one_or_none()
            
        if not report:
            raise ReportNotFoundError(patient_id)
        
        # Get patient name
        p_result = await db.execute(select(PatientModel).where(PatientModel.id == report.patient_id))
        patient = p_result.scalar_one()

        return TriageReport(
            patient_id=report.id,
            patient_name=patient.name,
            triage_level=TriageLevel(report.triage_level),
            confidence_score=report.confidence_score,
            reasoning=report.reasoning,
            red_flags=report.red_flags,
            matched_department=report.matched_department,
            recommended_action=report.recommended_action,
            estimated_wait_minutes=report.estimated_wait_minutes,
            capacity_flag=report.capacity_flag,
            next_best_department=report.next_best_department
        )

    async def escalate_patient(self, db: AsyncSession, patient_id: str) -> TriageReport:
        result = await db.execute(select(TriageReportModel).where(TriageReportModel.patient_id == patient_id))
        report = result.scalar_one_or_none()
        if not report:
            raise ReportNotFoundError(patient_id)
        
        report.triage_level = TriageLevel.EMERGENCY.value
        report.reasoning = "Manually escalated to emergency level."
        
        # Re-match department for emergency level
        best_dept, capacity_flag, fallback_dept = self.department_matcher.find_best_department(
            TriageLevel.EMERGENCY, []
        )
        report.matched_department = best_dept["name"] if best_dept else "None"
        report.capacity_flag = capacity_flag
        report.next_best_department = fallback_dept["name"] if fallback_dept else None
        report.recommended_action = self._get_recommended_action(TriageLevel.EMERGENCY)
        
        await db.commit()
        await db.refresh(report)
        return await self.get_report(db, patient_id)
