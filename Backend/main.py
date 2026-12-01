from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

import agent
import knowledge
import models, schemas
from database import engine, Base, get_db
from rules import classify, UNITS, has_red_flag
from security import hash_password, verify_password, create_token
from deps import get_current_user, require_doctor, get_patient_if_allowed

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Clinic AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- auth

@app.post("/auth/register", response_model=schemas.PatientOut, status_code=201)
def register(data: schemas.UserRegister, db: Session = Depends(get_db)):
    email = data.email.lower()
    existing = db.scalar(select(models.User).where(models.User.email == email))
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = models.User(email=email, hashed_password=hash_password(data.password), role="patient")
    db.add(user)
    db.flush()

    patient = models.Patient(
        user_id=user.id, name=data.name, sex=data.sex, date_of_birth=data.date_of_birth
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@app.post("/auth/login", response_model=schemas.TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(models.User).where(models.User.email == form.username.lower()))
    if user is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_token(user.id, user.role), "token_type": "bearer"}


@app.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(get_current_user)):
    return user


@app.get("/me/patient", response_model=schemas.PatientOut)
def my_patient(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = db.scalar(select(models.Patient).where(models.Patient.user_id == user.id))
    if patient is None:
        raise HTTPException(status_code=404, detail="No patient profile for this account")
    return patient


# ---------------------------------------------------------------- patients and vitals

@app.get("/patients", response_model=list[schemas.PatientOut])
def list_patients(doctor: models.User = Depends(require_doctor), db: Session = Depends(get_db)):
    return db.scalars(select(models.Patient)).all()


@app.post("/patients/{patient_id}/vitals", response_model=schemas.VitalOut, status_code=201)
def add_vital(
    patient_id: int,
    data: schemas.VitalCreate,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = get_patient_if_allowed(patient_id, user, db)
    status = classify(data.vital_type, data.value, data.value2, patient.sex)
    reading = models.VitalReading(
        patient_id=patient.id,
        vital_type=data.vital_type,
        value=data.value,
        value2=data.value2,
        unit=UNITS[data.vital_type],
        status=status,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


@app.get("/patients/{patient_id}/vitals", response_model=list[schemas.VitalOut])
def list_vitals(
    patient_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_patient_if_allowed(patient_id, user, db)
    query = (
        select(models.VitalReading)
        .where(models.VitalReading.patient_id == patient_id)
        .order_by(models.VitalReading.measured_at.desc())
    )
    return db.scalars(query).all()


# ---------------------------------------------------------------- symptoms and AI

def latest_vitals_text(patient) -> str:
    readings = sorted(patient.readings, key=lambda r: r.measured_at, reverse=True)
    seen = {}
    for r in readings:
        if r.vital_type not in seen:
            seen[r.vital_type] = r
    if not seen:
        return "No vitals recorded."
    lines = []
    for r in seen.values():
        value = f"{r.value}/{r.value2}" if r.value2 else f"{r.value}"
        lines.append(f"- {r.vital_type}: {value} {r.unit} ({r.status})")
    return "\n".join(lines)


@app.post("/patients/{patient_id}/symptoms", response_model=schemas.SymptomResult, status_code=201)
def report_symptoms(
    patient_id: int,
    data: schemas.SymptomCreate,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = get_patient_if_allowed(patient_id, user, db)

    report = models.SymptomReport(patient_id=patient.id, raw_text=data.text)
    db.add(report)
    db.commit()
    db.refresh(report)

    rule_emergency = has_red_flag(data.text)      # our rule, not the AI

    # Look up trusted passages. If this fails we continue without references.
    try:
        refs = knowledge.search(db, data.text + "\n" + latest_vitals_text(patient))
    except Exception as e:
        print("Knowledge search failed:", e)
        refs = []

    try:
        draft = agent.generate_care_plan(
            age=agent.calculate_age(patient.date_of_birth),
            sex=patient.sex,
            vitals_text=latest_vitals_text(patient),
            symptom_text=data.text,
            references=refs,
        )
    except Exception as e:
        print("AI error:", e)
        raise HTTPException(status_code=502, detail="Symptoms saved, but the AI draft failed. Try again later.")

    plan = draft.model_dump()
    plan["references"] = [{"n": i + 1, **r} for i, r in enumerate(refs)]
    # We attach the retrieved passages ourselves, so the doctor sees what was
    # really retrieved, not what the AI claims it used.

    print("RULE red flag:", rule_emergency, "| AI urgency:", plan["urgency"])
    if rule_emergency:
        plan["urgency"] = "emergency"             # the rule can raise urgency, never lower it

    care_plan = models.CarePlan(
        patient_id=patient.id,
        symptom_report_id=report.id,
        status="draft",
        urgency=plan["urgency"],
        plan=plan,
    )
    db.add(care_plan)
    db.commit()
    db.refresh(care_plan)

    if rule_emergency:
        message = "Your symptoms may be serious. Please contact emergency services or go to the nearest hospital now."
    elif plan["urgency"] in ("urgent", "emergency"):
        message = ("Your symptoms were sent to your doctor and marked high priority. "
                   "If you get chest pain, trouble breathing, fainting or you feel much worse, "
                   "go to the nearest hospital right away.")
    else:
        message = "Your symptoms were sent to your doctor for review."

    return {
        "symptom_report_id": report.id,
        "care_plan_id": care_plan.id,
        "emergency": rule_emergency,
        "message": message,
    }


# ---------------------------------------------------------------- care plans

@app.get("/care-plans", response_model=list[schemas.CarePlanOut])
def list_care_plans(
    status: str = "draft",
    doctor: models.User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    query = select(models.CarePlan).where(models.CarePlan.status == status)
    return db.scalars(query.order_by(models.CarePlan.created_at.desc())).all()


@app.patch("/care-plans/{plan_id}/review", response_model=schemas.CarePlanOut)
def review_care_plan(
    plan_id: int,
    data: schemas.CarePlanReview,
    doctor: models.User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    plan = db.get(models.CarePlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Care plan not found")
    if plan.status != "draft":
        raise HTTPException(status_code=400, detail="This plan was already reviewed")

    if data.edited_plan is not None:
        new_plan = data.edited_plan.model_dump()
        new_plan["references"] = plan.plan.get("references", [])
        # Keep the retrieved sources: the browser's edited plan doesn't include them.
        plan.plan = new_plan
        plan.urgency = data.edited_plan.urgency
    plan.status = data.decision
    plan.doctor_notes = data.doctor_notes
    plan.reviewed_by = doctor.id
    plan.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(plan)
    return plan


@app.get("/patients/{patient_id}/care-plans", response_model=list[schemas.CarePlanOut])
def patient_care_plans(
    patient_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_patient_if_allowed(patient_id, user, db)
    query = select(models.CarePlan).where(models.CarePlan.patient_id == patient_id)
    if user.role == "patient":
        query = query.where(models.CarePlan.status == "approved")
    return db.scalars(query.order_by(models.CarePlan.created_at.desc())).all()


# ---------------------------------------------------------------- doctor dashboard

URGENCY_ORDER = {"emergency": 0, "urgent": 1, "soon": 2, "routine": 3}
# Lower number = shown first.


@app.get("/doctor/care-plans", response_model=list[schemas.QueueItem])
def doctor_queue(
    status: str = "draft",
    doctor: models.User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    plans = db.scalars(select(models.CarePlan).where(models.CarePlan.status == status)).all()
    items = []
    for cp in plans:
        patient = db.get(models.Patient, cp.patient_id)
        report = db.get(models.SymptomReport, cp.symptom_report_id)
        items.append({
            "id": cp.id,
            "patient_id": patient.id,
            "patient_name": patient.name,
            "patient_age": agent.calculate_age(patient.date_of_birth),
            "patient_sex": patient.sex,
            "symptom_text": report.raw_text,
            "status": cp.status,
            "urgency": cp.urgency,
            "plan": cp.plan,
            "doctor_notes": cp.doctor_notes,
            "created_at": cp.created_at,
        })
    items.sort(key=lambda i: (URGENCY_ORDER.get(i["urgency"], 4), -i["created_at"].timestamp()))
    return items