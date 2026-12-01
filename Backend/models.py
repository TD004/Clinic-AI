from datetime import date, datetime
from typing import Optional
from sqlalchemy import String, ForeignKey, func, Text, JSON
from sqlalchemy import String, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):                          # "users" table: anyone who can log in
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # unique=True: the database refuses two accounts with the same email.
    # index=True: makes looking up a user by email fast (used at every login).

    hashed_password: Mapped[str] = mapped_column(String(255))
    # The bcrypt hash, never the real password.

    role: Mapped[str] = mapped_column(String(20))
    # "doctor" or "patient". This drives authorization.


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), unique=True)
    # Links this patient profile to a login account.
    # unique=True: one account can own only one profile.

    name: Mapped[str] = mapped_column(String(100))
    sex: Mapped[str] = mapped_column(String(10))
    date_of_birth: Mapped[date]

    readings: Mapped[list["VitalReading"]] = relationship(back_populates="patient")


class VitalReading(Base):
    __tablename__ = "vital_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    vital_type: Mapped[str] = mapped_column(String(30))
    value: Mapped[float]
    value2: Mapped[Optional[float]]
    unit: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    measured_at: Mapped[datetime] = mapped_column(server_default=func.now())

    patient: Mapped["Patient"] = relationship(back_populates="readings")

class SymptomReport(Base):
    __tablename__ = "symptom_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    raw_text: Mapped[str] = mapped_column(Text)
    reported_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CarePlan(Base):
    __tablename__ = "care_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    symptom_report_id: Mapped[int] = mapped_column(ForeignKey("symptom_reports.id"))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    urgency: Mapped[str] = mapped_column(String(20))
    plan: Mapped[dict] = mapped_column(JSON)
    doctor_notes: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[Optional[datetime]]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(200))
    # Which document this came from (the file name). This becomes the citation.
    text: Mapped[str] = mapped_column(Text)
    # The passage itself.
    embedding: Mapped[list] = mapped_column(JSON)
    # The list of numbers for this passage, stored as JSON.