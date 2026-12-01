import sys
from pathlib import Path

from database import SessionLocal, Base, engine
import models
from knowledge import embed

Base.metadata.create_all(bind=engine)

FOLDER = Path("knowledge")        # put your .txt documents in clinic-ai\knowledge
MAX_CHARS = 350                  # target passage size


def make_chunks(text: str) -> list:
    # Split on blank lines into paragraphs, then merge small paragraphs
    # until a chunk is about MAX_CHARS long.
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for p in paragraphs:
        if current and len(current) + len(p) > MAX_CHARS:
            chunks.append(current)
            current = p
        else:
            current = (current + "\n\n" + p).strip()
    if current:
        chunks.append(current)
    return chunks


files = sorted(FOLDER.glob("*.txt"))
if not files:
    sys.exit("No .txt files found in the 'knowledge' folder.")

db = SessionLocal()
for path in files:
    db.query(models.KnowledgeChunk).filter(models.KnowledgeChunk.source == path.name).delete()
    # Re-running replaces the old version of the same file.
    text = path.read_text(encoding="utf-8")
    chunks = make_chunks(text)
    for chunk in chunks:
        db.add(models.KnowledgeChunk(source=path.name, text=chunk, embedding=embed(chunk)))
    db.commit()
    print(f"{path.name}: {len(chunks)} passage(s) stored")
db.close()
print("Done.")