import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()
# Reads the .env file and puts its lines into environment variables.

DATABASE_URL = os.getenv("DATABASE_URL")
# Fetches the value we wrote in .env. Nothing secret is in the code now.
if DATABASE_URL is None:
    raise RuntimeError("DATABASE_URL is missing. Check your .env file.")
# Stops with a clear message instead of a confusing error later.
# Address of the database. Format:
# type+driver://username:password@host:port/database_name
# Replace "yourpassword" with your PostgreSQL password.

engine = create_engine(DATABASE_URL)
# The engine manages the connection to PostgreSQL.

SessionLocal = sessionmaker(bind=engine, autoflush=False)
# Each time we call SessionLocal(), we get a new session tied to this engine.
# autoflush=False: don't send changes to the DB until we explicitly commit.

class Base(DeclarativeBase):
    pass
# Empty parent class. SQLAlchemy uses it to keep track of all our tables.

def get_db():
    db = SessionLocal()      # open a session when a request starts
    try:
        yield db             # hand it to the endpoint that needs it
    finally:
        db.close()           # always close it afterwards, even if an error happened