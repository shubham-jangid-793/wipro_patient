# MediAssist AI Triage Agent

AI-powered patient triage and care routing system built with FastAPI, PostgreSQL/SQLite, and OpenAI.

## 📄 Documentation
For a detailed mapping of **Functional Requirements**, and architecture notes, please see:
👉 **[ASSESSMENT_DOC.md](./ASSESSMENT_DOC.md)**

### ✅ Acceptance Criteria (Fully Implemented)
```json
{
  "AC-1": {
    "Given": "a valid patient JSON with symptoms is submitted",
    "When": "POST /triage is called",
    "Then": "API returns HTTP 200 with a patient_id, triage_level, and matched_department"
  },
  "AC-2": {
    "Given": "patient reports chest pain AND shortness of breath",
    "When": "POST /triage is called",
    "Then": "triage_level is EMERGENCY and red_flags[] contains CARDIAC_EVENT_RISK"
  },
  "AC-3": {
    "Given": "matched department shows 0 available slots",
    "When": "triage routing runs",
    "Then": "response includes capacity_flag: true and a next_best_department suggestion"
  },
  "AC-4": {
    "Given": "patient reports face drooping, arm weakness, and speech difficulty",
    "When": "POST /triage is processed",
    "Then": "triage_level is EMERGENCY override and red_flags[] contains STROKE_RISK — regardless of LLM output"
  },
  "AC-5": {
    "Given": "patient age is 8 and symptoms include fever > 39C",
    "When": "POST /triage is called",
    "Then": "system returns triage_level: URGENT, matched_department: Pediatrics, red_flags: PEDIATRIC_HIGH_FEVER"
  },
  "AC-6": {
    "Given": "the symptoms field is missing or empty in the request",
    "When": "POST /triage is called",
    "Then": "API returns HTTP 422 with a structured validation error listing missing fields"
  }
}
```

## 🚀 Getting Started

### 1. Prerequisites & Environment Variables
- Python 3.10+ or Docker installed.
- Create a `.env` file in the root directory and add your configurations:
```ini
OPENAI_API_KEY=sk-abcdef1234567890abcdef1234567890abcdef12
LLM_MODEL=gpt-4o
LOG_LEVEL=INFO
PORT=8000
DATABASE_URL=sqlite+aiosqlite:///./mediassist.db
```

### 2. Quick Start (Docker) - Recommended
Build and start the application along with its persistent database volume using a single command:
```bash
sudo docker-compose up -d --build
```
The server will start on `http://localhost:8000/`. You can access the **Interactive UI** right at the root!

### 3. Quick Start (Local script)
If you don't have Docker, you can run the application directly on your machine:
```bash
bash run.sh
```

### 4. Running Tests
- **API Functional Tests (AC Verification)**:
  ```bash
  python3 tests/test_api.py
  ```
- **Logic & Red-Flag Unit Tests**:
  ```bash
  python3 -m pytest tests/test_logic.py
  ```

## 📡 Sample API Request (cURL)

**POST /triage** - Submit a patient for AI assessment:
```bash
curl -X POST "http://localhost:8000/triage" \
     -H "Content-Type: application/json" \
     -d '{
           "patient_name": "Jane Doe",
           "age": 45,
           "gender": "Female",
           "symptoms": ["chest pain", "shortness of breath", "dizziness"],
           "medical_history_notes": "History of hypertension"
         }'
```

## 🛠 Tech Stack
- **Framework**: FastAPI (Async)
- **DB**: SQLAlchemy 2.0 + asyncpg/aiosqlite
- **AI**: OpenAI GPT-4o (with safety-override engine and SSE Streaming)
- **Validation**: Pydantic v2
- **Logging**: JSON Structured Logging (HIPAA-conscious via UUID logging)
