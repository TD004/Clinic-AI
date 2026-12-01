from database import SessionLocal
import knowledge

db = SessionLocal()
for q in [
    "headache and dizziness with high blood pressure",
    "tired and pale, low haemoglobin",
    "itchy rash on my arm",
]:
    print("\nQUERY:", q)
    results = knowledge.search(db, q)
    if not results:
        print("  no passages matched")
    for r in results:
        print(f"  {r['score']}  {r['source']}: {r['text'][:80]}...")
db.close()