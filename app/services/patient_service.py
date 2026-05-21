import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from app.db.models import Patient
from app.models.schemas import PatientInput, PatientUpdate
from app.utils.exceptions import PatientAlreadyExistsError, PatientNotFoundError

class PatientService:
    @staticmethod
    async def create_patient(db: AsyncSession, patient_data: PatientInput) -> Patient:
        # Check if patient with same name already exists
        existing = await db.execute(select(Patient).where(Patient.name == patient_data.patient_name))
        if existing.scalar_one_or_none():
            raise PatientAlreadyExistsError(patient_data.patient_name)

        new_patient = Patient(
            id=str(uuid.uuid4()),
            name=patient_data.patient_name,
            age=patient_data.age,
            gender=patient_data.gender,
            medical_history_notes=patient_data.medical_history_notes
        )
        db.add(new_patient)
        await db.commit()
        await db.refresh(new_patient)
        return new_patient

    @staticmethod
    async def get_patient(db: AsyncSession, patient_id: str) -> Patient:
        result = await db.execute(select(Patient).where(Patient.id == patient_id))
        patient = result.scalar_one_or_none()
        if not patient:
            raise PatientNotFoundError(patient_id)
        return patient

    @staticmethod
    async def get_all_patients(db: AsyncSession) -> List[Patient]:
        result = await db.execute(select(Patient))
        return result.scalars().all()

    @staticmethod
    async def update_patient(db: AsyncSession, patient_id: str, update_data: PatientUpdate) -> Patient:
        patient = await PatientService.get_patient(db, patient_id)
        
        update_dict = update_data.model_dump(exclude_unset=True)
        # Rename patient_name to name if present
        if "patient_name" in update_dict:
            update_dict["name"] = update_dict.pop("patient_name")

        for key, value in update_dict.items():
            setattr(patient, key, value)
        
        await db.commit()
        await db.refresh(patient)
        return patient

    @staticmethod
    async def delete_patient(db: AsyncSession, patient_id: str) -> bool:
        patient = await PatientService.get_patient(db, patient_id)
        await db.delete(patient)
        await db.commit()
        return True
