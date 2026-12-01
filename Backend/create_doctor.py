import getpass       # reads a password without showing it on screen

from sqlalchemy import select

from database import SessionLocal, Base, engine
import models
from security import hash_password

Base.metadata.create_all(bind=engine)
# Makes sure the tables exist before we try to add a user.

email = input("Doctor email: ").strip().lower()
password = getpass.getpass("Password (min 8 chars): ")
# getpass hides what you type, so nothing appears while typing. This is normal.

if len(password) < 8:
    raise SystemExit("Password must be at least 8 characters.")

db = SessionLocal()

existing = db.scalar(select(models.User).where(models.User.email == email))
if existing:
    db.close()
    raise SystemExit("That email is already registered. Use a different email.")
# The email column is unique, so we check first and give a clear message.

db.add(models.User(email=email, hashed_password=hash_password(password), role="doctor"))
db.commit()
db.close()
print("Doctor created. You can now log in with this email and password.")