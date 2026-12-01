import math
import os

import ollama
from dotenv import load_dotenv
from sqlalchemy import select

import models

load_dotenv()

EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
client = ollama.Client(host="http://localhost:11434", timeout=120)


def embed(text: str, kind: str = "document") -> list:
    # nomic-embed-text works best when told whether the text is a stored
    # document or a search query, using these prefixes.
    prefix = "search_document: " if kind == "document" else "search_query: "
    response = client.embed(model=EMBED_MODEL, input=prefix + text)
    return response.embeddings[0]       # the list of numbers for our one text


def cosine(a: list, b: list) -> float:
    dot = sum(x * y for x, y in zip(a, b))              # multiply pairwise, add up
    norm_a = math.sqrt(sum(x * x for x in a))           # "length" of a
    norm_b = math.sqrt(sum(y * y for y in b))           # "length" of b
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
    # 1.0 = same direction (same meaning), near 0 = unrelated.


def search(db, query: str, k: int = 4, min_score: float = 0.55) -> list:
    query_vec = embed(query, kind="query")
    chunks = db.scalars(select(models.KnowledgeChunk)).all()
    scored = [(cosine(query_vec, c.embedding), c) for c in chunks]
    scored.sort(key=lambda pair: pair[0], reverse=True)       # best first
    print("Knowledge scores:", [round(s, 2) for s, _ in scored[:k]])
    # Printed so you can tune min_score by looking at real numbers.
    return [
        {"source": c.source, "text": c.text, "score": round(s, 3)}
        for s, c in scored[:k]
        if s >= min_score       # ignore weak matches instead of forcing bad ones
    ]