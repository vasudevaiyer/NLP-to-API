# OCI GenAI Leave Management Demo (NLP-to-API with Multi‑Agent + FastAPI + Streamlit)

A simple demo that shows how natural language requests can be translated into backend API calls using a small set of AI agents powered by OCI Generative AI. Users interact via a Streamlit chat UI. Under the hood, agents parse intent and entities, validate business rules, invoke FastAPI endpoints, and return structured results.

## High-level Architecture
- UI (Streamlit): Chat interface where the user types natural language.
- Agents (Python + OCI GenAI):
  - Intent & Entity Extraction Agent parses the user text and produces a structured payload.
  - Validation Agent checks business rules (e.g., leave type present, days positive, balance sufficient).
  - API Invocation Agent calls the FastAPI backend with the constructed payload.
  - Orchestrator coordinates the above and formats the final response.
- Backend (FastAPI): Exposes JSON APIs for checking balances and applying leave, backed by static mock data.

```
User → Streamlit Chat → Orchestrator
  → Intent/Entity (OCI GenAI) → Validation (Backend /check_leave_balance)
  → API Invocation (Backend /apply_leave or /check_leave_balance)
  → Response → Streamlit
```

## Repo Layout and What Each File Does

- requirements.txt
  - Python dependencies (FastAPI, Streamlit, OCI SDK, etc.).

- backend/
  - __init__.py: Package marker.
  - data.py: In-memory mock employee data (single user E001) and small date helpers.
  - models.py: Pydantic models (request/response) for API type safety and JSON I/O.
  - service.py: Core business logic to read balances and apply leave (deducts balance, basic rules).
  - app.py: FastAPI app exposing routes:
    - GET /health: Liveness check
    - POST /check_leave_balance: Returns one or all leave balances
    - POST /apply_leave: Validates and applies leave, returns updated balance

- agents/
  - __init__.py: Package marker.
  - oci_genai.py: Lightweight wrapper around OCI Generative AI Inference Client.
    - chat(): Calls the chat endpoint. Supports both model_id and serving_mode styles (SDK compatibility).
    - chat_json(): Instructs the model to return strict JSON and parses it. Falls back to snippet extraction if needed.
    - Configuration sources:
      - OCI config: /home/opc/.oci/config (DEFAULT unless you change it in the UI)
      - Region: from OCI config or UI field
      - Compartment OCID: from GENAI_COMPARTMENT_OCID, config entry, or tenancy OCID as last resort
      - Model ID: GENAI_MODEL_ID (default "meta.llama-3.1-8b-instruct")
  - intent_agent.py: Intent & Entity Extraction Agent.
    - Prompts OCI GenAI to produce JSON with keys: intent, employee_id, leave_type, days, start_date.
    - Normalizes leave type synonyms (vacation/pto → Annual) and infers dates like today/tomorrow.
    - Includes a deterministic heuristic fallback if GenAI is unavailable or returns invalid JSON.
  - validation_agent.py: Validation Agent.
    - Basic input checks (leave type present, days > 0).
    - Verifies sufficient balance by calling backend /check_leave_balance.
  - api_agent.py: API Invocation Agent.
    - Wraps POST calls to backend /check_leave_balance and /apply_leave and returns JSON.
  - orchestrator.py: Wires everything together.
    - For check_balance, calls backend and formats a friendly summary.
    - For apply_leave, runs validation first then calls backend, returning approval message + remaining balance.

- ui/
  - __init__.py: Package marker.
  - app.py: Streamlit chat UI.
    - Adds project root to sys.path for reliable imports.
    - Ensures backend is running (spawns uvicorn if needed) when the UI starts.
    - Sidebar settings: OCI profile, region, compartment OCID, model ID.
    - Chat history with st.chat_message; shows a Details expander with raw payloads.

## How OCI GenAI Understands Intent and Routes the Request
1. The IntentEntityAgent sends a structured system prompt to OCI GenAI describing:
   - Allowed intents: check_balance, apply_leave
   - Allowed leave types and synonyms
   - Output schema: a compact JSON with intent, employee_id, leave_type, days, start_date
2. The model returns JSON; we then:
   - Normalize leave type (e.g., “vacation leave” → Annual)
   - Coerce days to float when present
   - Resolve start_date with simple rules (today/tomorrow or parse dates)
3. The Orchestrator uses the parsed intent to choose the path:
   - check_balance → call API Invocation Agent → backend /check_leave_balance
   - apply_leave → Validation Agent checks basic rules and balance → API Invocation Agent → backend /apply_leave
4. Responses are summarized into a friendly message and displayed in the chat.

If the model returns invalid JSON or fails, the agent falls back to simple, deterministic regex-based parsing so the demo remains functional.

## Backend API Contracts
- POST /check_leave_balance
  - Request: { "employee_id": "E001", "leave_type": "Sick" } (leave_type optional; omitted returns all)
  - Response: { "employee_id": "E001", "balances": { "Sick": 8 } }

- POST /apply_leave
  - Request: { "employee_id": "E001", "leave_type": "Annual", "days": 2, "start_date": "2026-02-18" }
  - Response: {
      "employee_id": "E001",
      "leave_type": "Annual",
      "days_applied": 2,
      "remaining_balance": 10,
      "status": "APPROVED",
      "message": "Approved 2 day(s) of Annual leave."
    }

## Prerequisites
- Python virtual environment exists at /u01/venv (already used in this repo).
- OCI credentials available at /home/opc/.oci/config with a working profile (DEFAULT by default).
- GenAI access enabled in your tenancy and the chosen region.

## Configuration
You can set these environment variables (or edit in the Streamlit sidebar):
- OCI_PROFILE: Defaults to DEFAULT; read from /home/opc/.oci/config
- OCI_REGION: If omitted, taken from the OCI config
- GENAI_COMPARTMENT_OCID: Compartment for GenAI inference (falls back to config entry or tenancy OCID)
- GENAI_MODEL_ID: e.g., meta.llama-3.1-8b-instruct (default)
- LEAVE_BACKEND_URL: Defaults to http://127.0.0.1:8000

## Running the Demo
- Option A: Use Streamlit (auto-starts backend if needed)
  - /u01/venv/bin/streamlit run ui/app.py --server.port 8501 --server.headless true
  - Open http://127.0.0.1:8501 (or the External URL shown in the Streamlit logs)

- Option B: Start services manually
  - Backend: /u01/venv/bin/python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
  - UI: /u01/venv/bin/streamlit run ui/app.py --server.port 8501 --server.headless true

## Example Prompts
- “How many sick leaves do I have left?”
- “Apply 2 days of annual leave starting tomorrow.”
- “Book 0.5 day sick leave on 2026-02-21.”

## Extending the Demo
- Multiple employees: Add more records to backend/data.py and pass employee_id in the prompt.
- Additional leave types or policies: Update ALLOWED_TYPES in agents/intent_agent.py and backend balances.
- Date ranges and partial days: Expand models and service logic to handle end_date, half-days, etc.
- Persistence: Replace the in-memory data store with a database.

## Troubleshooting
- ModuleNotFoundError: When running Streamlit from another CWD, ui/app.py adds the project root to sys.path to fix imports.
- Backend not reachable: UI tries to spawn uvicorn; check /health at http://127.0.0.1:8000/health.
- OCI errors: Verify /home/opc/.oci/config profile, region, and GENAI_COMPARTMENT_OCID. Ensure the model ID is available in your region and tenancy.
- Model returns non-JSON: The agent attempts to extract a JSON object; otherwise, it falls back to regex heuristics.

---
This project is for demonstration purposes only and omits authentication, authorization, persistence, and production-grade error handling.
