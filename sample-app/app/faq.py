import json
import re
from dataclasses import dataclass
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "faqs.json"

STOP_WORDS = {
    "a", "an", "the", "is", "are", "do", "does", "i", "my", "to", "of", "in",
    "on", "for", "how", "what", "can", "and", "or", "it", "with", "me", "you",
}


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in STOP_WORDS}


@dataclass(frozen=True)
class Faq:
    id: str
    category: str
    question: str
    answer: str


class FaqStore:
    def __init__(self, faqs: list[Faq]):
        self.faqs = faqs

    @classmethod
    def from_file(cls, path: Path = DATA_FILE) -> "FaqStore":
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls([Faq(**item) for item in raw])

    def best_match(self, question: str) -> Faq | None:
        query = tokenize(question)
        if not query:
            return None
        scored = [
            (len(query & tokenize(f.question + " " + f.answer)), f) for f in self.faqs
        ]
        score, best = max(scored, key=lambda pair: pair[0])
        return best if score > 0 else None
