import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Check your .env file.")
# No default fallback anymore. A missing secret must stop the app, not silently use a weak one.

ALGORITHM = "HS256"
TOKEN_MINUTES = 60

def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    # .encode turns text into bytes (bcrypt works on bytes).
    # gensalt() adds random data so two identical passwords get different hashes.
    return hashed.decode("utf-8")      # back to text so it fits in a String column


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    # Re-hashes the typed password and compares. True if they match.


def create_token(user_id: int, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    payload = {"sub": str(user_id), "role": role, "exp": expire}
    # "sub" (subject) = who this token is for. "exp" = expiry time.
    # jwt checks "exp" automatically when decoding.
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)