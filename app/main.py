import os
import logging
from typing import List
from fastapi import FastAPI, HTTPException, status, Request, Depends
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import PatientInput, TriageReport, PatientUpdate, PatientResponse
from app.services.triage_service import TriageService
from app.services.patient_service import PatientService
from app.db.database import init_db, get_db

# Load environment variables
load_dotenv()

# Configure Logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MediAssist AI Triage Agent",
    description="AI-powered patient triage and care routing API with PostgreSQL.",
    version="1.1.0"
)

triage_service = TriageService()

# Mount the static directory for the Frontend UI
# We mount it at /static for assets, and serve index.html explicitly at root
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", include_in_schema=False)
async def serve_frontend():
    return FileResponse("static/index.html")

@app.on_event("startup")
async def startup_event():
    logger.info("Initializing database...")
    await init_db()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body}
    )

# --- Triage Endpoints ---

@app.post("/triage", response_model=TriageReport, status_code=status.HTTP_200_OK)
async def create_triage(patient: PatientInput, db: AsyncSession = Depends(get_db)):
    """
    Submit patient symptoms and history to get a triage assessment.
    """
    return await triage_service.core_triage_flow(db, patient)

@app.post("/triage/stream")
async def create_triage_stream(patient: PatientInput, db: AsyncSession = Depends(get_db)):
    """
    Submit patient symptoms to get a real-time streaming triage assessment using SSE.
    """
    return StreamingResponse(
        triage_service.core_triage_flow_stream(db, patient),
        media_type="text/event-stream"
    )

@app.get("/report/{patient_id}", response_model=TriageReport)
async def get_triage_report(patient_id: str, db: AsyncSession = Depends(get_db)):
    """
    Retrieve an existing triage report by patient ID or report ID.
    """
    return await triage_service.get_report(db, patient_id)

@app.post("/escalate/{patient_id}", response_model=TriageReport)
async def escalate_patient(patient_id: str, db: AsyncSession = Depends(get_db)):
    """
    Manually escalate a patient to EMERGENCY level.
    """
    return await triage_service.escalate_patient(db, patient_id)

# --- Patient CRUD Endpoints ---

@app.post("/patients", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(patient: PatientInput, db: AsyncSession = Depends(get_db)):
    return await PatientService.create_patient(db, patient)

@app.get("/patients", response_model=List[PatientResponse])
async def get_all_patients(db: AsyncSession = Depends(get_db)):
    return await PatientService.get_all_patients(db)

@app.get("/patients/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: str, db: AsyncSession = Depends(get_db)):
    return await PatientService.get_patient(db, patient_id)

@app.patch("/patients/{patient_id}", response_model=PatientResponse)
async def update_patient(patient_id: str, update_data: PatientUpdate, db: AsyncSession = Depends(get_db)):
    return await PatientService.update_patient(db, patient_id, update_data)

@app.delete("/patients/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(patient_id: str, db: AsyncSession = Depends(get_db)):
    await PatientService.delete_patient(db, patient_id)
    return None

@app.get("/health")
async def health_check():
    return {"status": "healthy", "database": "connected"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
