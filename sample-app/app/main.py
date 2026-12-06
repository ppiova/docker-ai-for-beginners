"""HelpDesk Assistant - the running example for Docker AI for Beginners.

Today it answers questions with simple keyword matching over a FAQ file.
In lessons 03-06, AI coding agents work on this codebase from inside a Docker
Sandbox. Lesson 09 runs them on a local model, and lesson 10 gives them tools (MCP).
"""

from fastapi import FastAPI, Query

from app.faq import FaqStore

app = FastAPI(title="HelpDesk Assistant", version="0.1.0")
store = FaqStore.from_file()


@app.get("/")
def root() -> dict:
    return {"name": "HelpDesk Assistant", "docs": "/docs"}


@app.get("/ask")
def ask(q: str = Query(..., min_length=3, description="Your question")) -> dict:
    match = store.best_match(q)
    if match is None:
        return {
            "question": q,
            "answer": "Sorry, I don't know that one yet. A human will follow up.",
            "source": None,
        }
    return {"question": q, "answer": match.answer, "source": match.id}
