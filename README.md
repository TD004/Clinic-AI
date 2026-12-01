# Clinic AI

A clinical decision-support prototype where patients log vitals and symptoms, an LLM drafts a care plan, and a **doctor reviews, edits and approves** it before the patient ever sees it.

> **Disclaimer:** This is a learning/portfolio prototype. It is **not** a medical device, has **not** been clinically validated, and must **not** be used with real patient data or for real medical decisions. All data in demos should be fictional.

![Screenshot placeholder: patient dashboard]([docs/patientdashboard.png](https://github.com/TD004/Clinic-AI/blob/main/PatientDashboard1.png))
![Screenshot placeholder: Patient dashboard]([docs/doctor-dashboard.png](https://github.com/TD004/Clinic-AI/blob/main/PatientDashboard2.png))
![Screenshot placeholder: Patient dashboard]([docs/doctor-dashboard.png](https://github.com/TD004/Clinic-AI/blob/main/PatientDashboard3.png))

---

## Features

**Patients**
- Register and log in (JWT authentication)
- Record vitals: blood pressure, glucose, haemoglobin, platelets, weight, height
- Automatic status for each reading (normal / low / high / critical)
- Vitals trend charts
- Describe symptoms in free text
- See **only doctor-approved** care plans (medicines, exercises, diet and precautions, warning signs, follow-up)

**Doctors**
- Separate doctor login (accounts created by an admin script, no self-registration)
- Review queue sorted by urgency (emergency, urgent, soon, routine)
- See the patient's own words, vitals, trend chart and the AI draft side by side
- Edit any part of the draft (medicines, exercises, precautions, urgency), then approve or reject
- See exactly which knowledge-base passages the AI was given

**Safety design**
- **Human in the loop:** AI output is always saved as a `draft`; patients cannot see drafts or rejected plans
- **Deterministic rules, not AI, classify vitals** (sex-specific haemoglobin ranges, BP and platelet thresholds)
- **Red-flag phrase detection** (e.g. "chest pain") overrides the AI and can only raise urgency, never lower it
- **Server-side authorization:** patients can only access their own records; doctor-only endpoints return 403 to others
- Only age and sex are sent to the AI, never name or email
- Patient text is treated as data, not instructions (prompt-injection mitigation)

**AI and RAG**
- Local LLM through [Ollama](https://ollama.com) (default `qwen2.5:7b`), so no patient data leaves the machine
- Structured output: the model must fill a Pydantic schema (`CarePlanDraft`), and invalid output is rejected and retried
- Retrieval-Augmented Generation: passages from a clinic knowledge base are embedded (`nomic-embed-text`), retrieved by cosine similarity, and passed to the model with numbered citations
- Retrieved passages are attached to the draft **by the server**, so the doctor sees what was really retrieved rather than what the model claims it used

---

## Architecture

```
 React (Vite, port 5173)
        |  fetch + JWT (Authorization: Bearer ...)
        v
 FastAPI (port 8000) --- Pydantic validation
        |
        +-- rules.py       vitals classification, red-flag detection
        +-- deps.py        authentication + role guards
        +-- knowledge.py   embeddings + similarity search (RAG)
        +-- agent.py       prompt + structured output from Ollama
        |
        v
 SQLAlchemy ORM --> PostgreSQL

 Ollama (port 11434): chat model + embedding model, running locally
```

**Request flow for a symptom report**

```
Patient submits symptoms
  -> saved to DB
  -> red-flag rule check (deterministic)
  -> knowledge-base search (embeddings)
  -> LLM drafts care plan (validated by Pydantic)
  -> rule can raise urgency to "emergency"
  -> stored as status = "draft"
Doctor reviews / edits -> approved or rejected
Patient sees the plan only if approved
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Recharts |
| Backend | Python, FastAPI, Uvicorn |
| Validation | Pydantic |
| Database | PostgreSQL, SQLAlchemy 2.0 |
| Auth | JWT (PyJWT), bcrypt, OAuth2 password flow |
| AI | Ollama (chat model + `nomic-embed-text` embeddings) |

---

## Project structure

```
clinic-ai/                  # backend
  main.py                   # API endpoints
  database.py               # DB connection and session
  models.py                 # SQLAlchemy tables
  schemas.py                # Pydantic request/response models
  rules.py                  # vitals thresholds, red-flag phrases
  security.py               # password hashing, JWT creation
  deps.py                   # auth dependencies and access checks
  agent.py                  # LLM prompt and care-plan generation
  knowledge.py              # embeddings and similarity search
  ingest.py                 # loads knowledge/*.txt into the DB
  create_doctor.py          # creates a doctor account
  check_rag.py              # prints retrieval scores for test queries
  knowledge/                # your .txt reference documents
  .env                      # secrets (never commit)

clinic-frontend/            # frontend
  src/
    api.js                  # all server calls
    App.jsx                 # routing by login state and role
    Login.jsx               # patient/doctor login and registration
    PatientDashboard.jsx
    DoctorDashboard.jsx
    VitalsChart.jsx
```

---

## Getting started

### Prerequisites
- Python 3.10+ (3.12 recommended)
- Node.js 20.19+ or 22.12+
- PostgreSQL
- [Ollama](https://ollama.com)

### 1. Models
```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```
Any chat model works; set it in `.env`. Smaller models (e.g. `llama3.2:3b`) run on less RAM but give weaker drafts.

### 2. Database
Create an empty PostgreSQL database named `clinic`.

### 3. Backend
```bash
cd clinic-ai
python -m venv venv
# Windows:  venv\Scripts\activate        macOS/Linux:  source venv/bin/activate
python -m pip install -r requirements.txt
```

Create `.env`:
```
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/clinic
SECRET_KEY=generate-with-python--c-"import secrets; print(secrets.token_hex(32))"
OLLAMA_MODEL=qwen2.5:7b
EMBED_MODEL=nomic-embed-text
```
If your password contains special characters, URL-encode them (`@` becomes `%40`).

Create a doctor account and load the knowledge base:
```bash
python create_doctor.py
python ingest.py
```

Run:
```bash
python -m uvicorn main:app --reload
```
API docs: http://127.0.0.1:8000/docs

### 4. Frontend
```bash
cd clinic-frontend
npm install
npm run dev
```
Open http://localhost:5173

---

## Usage

1. Choose **I am a Patient**, register with fictional details, add some vitals, and submit symptoms.
2. Wait for the local model to respond (the first call can take a minute or two while the model loads).
3. Log out, choose **I am a Doctor**, and log in with the account you created.
4. Open the case in **Needs review**, check the sources, edit if needed, and approve.
5. Log back in as the patient to see the approved plan.

---

## Main API endpoints

| Method | Path | Access |
|---|---|---|
| POST | `/auth/register` | Public (creates patients only) |
| POST | `/auth/login` | Public |
| GET | `/me`, `/me/patient` | Logged in |
| POST/GET | `/patients/{id}/vitals` | Owner patient or doctor |
| POST | `/patients/{id}/symptoms` | Owner patient or doctor |
| GET | `/patients/{id}/care-plans` | Patients see approved only |
| GET | `/doctor/care-plans?status=draft` | Doctor |
| PATCH | `/care-plans/{id}/review` | Doctor |

---

## Knowledge base

Put `.txt` files in `clinic-ai/knowledge/` and run `python ingest.py`. Use sources your clinician approves and that you have the right to use (for example WHO or public government guidelines). The included sample file is a **test placeholder, not a clinical guideline**.

Check retrieval quality with `python check_rag.py` and tune `min_score` in `knowledge.py` by looking at the printed scores. Embeddings are stored as JSON and compared in Python, which is fine for a few thousand passages; pgvector would be the next step for scale.

---

## Known limitations

- Vitals thresholds, the red-flag list and the LLM prompt are learning-grade and have **not** been reviewed by a clinician
- A 7B local model can over-triage, miss details, or ignore the provided passages; doctor review is mandatory by design
- Every doctor can currently see every patient (no doctor-patient assignment)
- No audit log, no live alerts for emergency cases
- Tables are created with `create_all`; there are no migrations yet
- Red-flag detection is English-only phrase matching
- JWT is kept in `localStorage`, which is acceptable for a demo but not for production
- No automated tests yet

## Roadmap

- [ ] Alembic database migrations
- [ ] Doctor-patient assignment and audit log
- [ ] Immediate alerts (email/SMS) for emergency cases
- [ ] pgvector for retrieval
- [ ] pytest suite for the rules engine and red-flag detection
- [ ] Lab report upload and parsing
- [ ] Docker setup and free-tier deployment

---

## Author

Your Name, [GitHub](https://github.com/your-username), [LinkedIn](https://linkedin.com/in/your-profile)

## License

Add a license of your choice (for example MIT) before publishing.
