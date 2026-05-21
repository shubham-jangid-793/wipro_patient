# MediAssist AI Triage Agent - Assessment Documentation

## 🚀 Quick Execution
1.  **Run Server**: `bash run.sh`
2.  **Run Logic Tests**: `pytest tests/test_logic.py`
3.  **Run API Tests**: `python3 tests/test_api.py`

---

## ✅ Acceptance Criteria (AC) Summary

| ID | Goal | Verification | Code Location |
| :--- | :--- | :--- | :--- |
| **AC-1** | Valid Submission | Successful report generated | `app/main.py` -> `create_triage` |
| **AC-2** | Cardiac Override | Chest pain + SOB = EMERGENCY | `app/services/red_flag_engine.py` |
| **AC-3** | Capacity Fallback | 0 slots -> Next Best Dept | `app/services/department_matcher.py` |
| **AC-4** | Stroke Override | FAST indicators = EMERGENCY | `app/services/red_flag_engine.py` |
| **AC-5** | Pediatric Fever | Age < 12 + Fever > 39C = URGENT | `app/services/red_flag_engine.py` |
| **AC-6** | Validation Error | Missing/Empty symptoms = 422 | `app/models/schemas.py` (`min_length=1`) |

---

## 🛠 Functional Requirements (FR) Implementation

*   **FR-1: Patient Ingestion**: Handled by Pydantic schemas in `app/models/schemas.py` and the `POST /triage` endpoint in `app/main.py`.
*   **FR-2: LLM Assessment**: Orchestrated in `TriageService.core_triage_flow`. Uses `LLMService` to classify severity and provide reasoning.
*   **FR-3: Red-Flag Detection**: **Safety Override Engine** in `app/services/red_flag_engine.py`. Hard-coded rules that execute *before* the LLM call to ensure safety.
*   **FR-4/FR-6: Dept Matching & Fallback**: Implementation in `DepartmentMatcher`. Uses specialty-keyword matching and available slot checks. Fallback logic triggers if `available_slots == 0`.
*   **FR-5: Report Generation**: Final report construction in `TriageService`. Returns structured JSON with `triage_level`, `matched_department`, and `red_flags`.

---

## 🛡 Non-Functional Requirements (NFR) Implementation

*   **NFR-1: High-Performance Async**: Native use of `asyncio`, `FastAPI`, `httpx`, and `SQLAlchemy (AsyncSession)` across all layers.
*   **NFR-2: LLM Safety-First**: The `RedFlagEngine` validates safety-critical indicators **before** passing data to the LLM, preventing model hallucinations for emergencies.
*   **NFR-3: Accurate Status Codes**:
    *   `200 OK`: Successful triage.
    *   `404 NOT FOUND`: Missing IDs.
    *   `409 CONFLICT`: Duplicate patient prevention logic.
    *   `422 UNPROCESSABLE ENTITY`: Payload validation errors.
*   **NFR-4: Observability**: Integrated `python-json-logger` for machine-readable triage logs.
*   **NFR-5: Production Modularity**: Service-oriented architecture separating Database, Schemas, Business Logic (Triage/Safety), and API Routing.

---

## 📂 Architecture Note
The system uses a **Safety-Override Pattern**. Unlike typical LLM apps that rely solely on the model, this agent uses a hard-coded "Red-Flag" layer that sits *between* the input and the LLM. This ensures that life-threatening cases are identified with 100% reliability, while the LLM handles complex natural-language reasoning for standard cases.
