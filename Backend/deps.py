from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import jwt

import models
from database import get_db
from security import SECRET_KEY, ALGORITHM

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
# Tells FastAPI: "read the token from the Authorization: Bearer <token> header".
# tokenUrl lets the docs page show a login button that calls /auth/login.


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # Checks the signature AND the expiry. Fails if either is wrong.
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized        # bad signature, expired, or malformed

    user = db.get(models.User, user_id)
    if user is None:
        raise unauthorized        # token is valid but the account no longer exists
    return user


def require_doctor(user: models.User = Depends(get_current_user)):
    # A guard built on top of the first guard.
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Doctors only")
    return user


def get_patient_if_allowed(patient_id: int, user: models.User, db: Session):
    patient = db.get(models.Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.role == "doctor" or patient.user_id == user.id:
        return patient            # doctors see everyone; patients only themselves
    raise HTTPException(status_code=403, detail="Not allowed to access this patient")