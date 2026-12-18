"""The HelpDesk answer service of lesson 12: the FAQ answered by a model on your machine.

Standard library only, like the ticket server of lesson 10: nothing to install.

How a question is answered:
  1. An embedding model turns the question into numbers, and the closest FAQ wins.
  2. If even the closest FAQ is not close enough (THRESHOLD), the service says it does
     not know, and the chat model is never called.
  3. Otherwise the chat model writes the answer from that one FAQ, with thinking off.

Compose's `models:` element gives the addresses: LLM_URL and LLM_MODEL for the chat
model, EMBED_URL and EMBED_MODEL for the embedding model. With no LLM_URL the service
refuses to start: there is no hidden fallback to a hosted model.
"""

import json
import math
import os
import pathlib
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = pathlib.Path(__file__).resolve().parent
FAQ_FILE = pathlib.Path(os.environ.get("FAQ_FILE", HERE / "faqs.json"))

# Measured in Lab 4 with ai/embeddinggemma-2 on the six FAQs: ten questions an FAQ
# answers scored 0.77 to 0.88, six that none answers 0.67 to 0.75. The gap is small:
# another model, or other FAQs, need their own number.
THRESHOLD = float(os.environ.get("THRESHOLD", "0.76"))

# A model on a CPU can take minutes on its first request, while it loads.
TIMEOUT = 600

SYSTEM = (
    "You are a helpdesk assistant. Answer the user's question in one or two sentences, "
    "using ONLY the FAQ below. If the FAQ does not answer it, say you do not know.\n\n"
)
DONT_KNOW = "Sorry, I don't know that one yet. A human will follow up."


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.load(resp)


def cosine(a, b):
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    if norm == 0:  # an all-zero vector is close to nothing
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / norm


class Helpdesk:
    def __init__(self, faqs, llm_url, llm_model, embed_url, embed_model, threshold=THRESHOLD):
        self.faqs = faqs
        self.llm_url, self.llm_model = llm_url, llm_model
        self.embed_url, self.embed_model = embed_url, embed_model
        self.threshold = threshold
        self._vectors = None

    def embed(self, texts):
        out = post(self.embed_url + "embeddings", {"model": self.embed_model, "input": texts})
        return [item["embedding"] for item in out["data"]]

    def closest(self, question):
        if self._vectors is None:  # embedded once, on the first question
            self._vectors = self.embed([f["question"] + " " + f["answer"] for f in self.faqs])
        [vector] = self.embed([question])
        scores = [cosine(vector, v) for v in self._vectors]
        best = max(range(len(scores)), key=scores.__getitem__)
        return self.faqs[best], scores[best]

    def ask(self, question):
        faq, score = self.closest(question)
        result = {"question": question, "score": round(score, 2)}
        if score < self.threshold:
            return {**result, "answer": DONT_KNOW, "source": None, "model": None}
        out = post(self.llm_url + "chat/completions", {
            "model": self.llm_model,
            "messages": [
                {"role": "system", "content": SYSTEM + f"Q: {faq['question']}\nA: {faq['answer']}"},
                {"role": "user", "content": question},
            ],
            "temperature": 0,
            # Thinking models write hidden reasoning first. For a one-FAQ answer it only
            # costs time: Lab 3 measures how much.
            "chat_template_kwargs": {"enable_thinking": False},
        })
        answer = out["choices"][0]["message"]["content"].strip()
        return {**result, "answer": answer, "source": faq["id"], "model": self.llm_model}


def make_handler(helpdesk):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/ask":
                return self.reply(404, {"error": "try /ask?q=..."})
            q = parse_qs(url.query).get("q", [""])[0].strip()
            if len(q) < 3:
                return self.reply(422, {"error": "q needs at least 3 characters"})
            try:
                return self.reply(200, helpdesk.ask(q))
            except OSError as exc:  # the model server is down or unreachable
                return self.reply(502, {"error": f"model server: {exc}"})
            except (ValueError, LookupError, TypeError) as exc:  # it answered something else
                return self.reply(502, {"error": f"model server: unexpected answer ({exc!r})"})

        def reply(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return Handler


def from_env(env=os.environ):
    missing = [k for k in ("LLM_URL", "LLM_MODEL", "EMBED_URL", "EMBED_MODEL") if not env.get(k)]
    if missing:
        sys.exit(f"missing {', '.join(missing)}: start me with `docker compose up`")
    faqs = json.loads(FAQ_FILE.read_text(encoding="utf-8"))
    return Helpdesk(faqs, env["LLM_URL"], env["LLM_MODEL"], env["EMBED_URL"], env["EMBED_MODEL"])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), make_handler(from_env())).serve_forever()
