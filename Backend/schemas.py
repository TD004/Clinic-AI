from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, ConfigDict, model_validator, EmailStr


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    sex: Literal["male", "female", "other"]
    date_of_birth: date


class PatientOut(PatientCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class VitalCreate(BaseModel):
    vital_type: Literal["bp", "glucose", "hemoglobin", "platelets", "weight", "height"]
    value: float = Field(gt=0)
    value2: Optional[float] = Field(default=None, gt=0)

    @model_validator(mode="after")
    def bp_needs_two_values(self):
        if self.vital_type == "bp" and self.value2 is None:
            raise ValueError("BP needs both systolic (value) and diastolic (value2)")
        return self


class VitalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    vital_type: str
    value: float
    value2: Optional[float]
    unit: str
    status: str
    measured_at: datetime


class UserRegister(PatientCreate):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str

class SymptomCreate(BaseModel):
    text: str = Field(min_length=5, max_length=2000)


class MedicineSuggestion(BaseModel):
    name: str
    dose: str
    frequency: str
    duration: str
    rationale: str
    warnings: list[str] = []


class CarePlanDraft(BaseModel):
    urgency: Literal["routine", "soon", "urgent", "emergency"]
    summary: str
    possible_conditions: list[str]
    medicines: list[MedicineSuggestion]
    exercises: list[str]
    diet_and_precautions: list[str]
    warning_signs: list[str]
    follow_up_days: int = Field(ge=1, le=90)
    confidence_notes: str


class CarePlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: int
    status: str
    urgency: str
    plan: dict
    doctor_notes: Optional[str] = None
    created_at: datetime


class CarePlanReview(BaseModel):
    decision: Literal["approved", "rejected"]
    doctor_notes: Optional[str] = None
    edited_plan: Optional[CarePlanDraft] = None


class SymptomResult(BaseModel):
    symptom_report_id: int
    care_plan_id: int
    emergency: bool
    message: str


class QueueItem(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    patient_age: int
    patient_sex: str
    symptom_text: str          # what the patient actually wrote
    status: str
    urgency: str
    plan: dict
    doctor_notes: Optional[str] = None
    created_at: datetime