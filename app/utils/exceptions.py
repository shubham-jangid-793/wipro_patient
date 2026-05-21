from fastapi import HTTPException, status

class MediAssistException(HTTPException):
    def __init__(self, status_code: int, detail: str):
        super().__init__(status_code=status_code, detail=detail)

class PatientAlreadyExistsError(MediAssistException):
    def __init__(self, name: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient with name '{name}' already exists."
        )

class PatientNotFoundError(MediAssistException):
    def __init__(self, patient_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID '{patient_id}' not found."
        )

class ReportNotFoundError(MediAssistException):
    def __init__(self, patient_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Triage report for patient ID '{patient_id}' not found."
        )
