# HelpDesk Assistant (sample app)

The running example for **Docker AI for Beginners**. One small app that grows with the course:

| Lesson | What happens to the app |
|---|---|
| 00 | You run it and its tests |
| 02 | It is the workspace of your first sandbox |
| 03–07 | Coding agents improve it from inside sandboxes |
| 12 | A service next to it answers its FAQs with a model on your machine |

Today it's deliberately simple: a FastAPI service that answers questions with keyword matching over [`data/faqs.json`](data/faqs.json).

## Run it

```bash
docker compose up --build
```

Then open <http://localhost:8000/docs> or:

```bash
curl "http://localhost:8000/ask?q=how%20do%20I%20reset%20my%20password"
```

The API listens on `127.0.0.1` only. Inside a sandbox, start it with `API_BIND=0.0.0.0` so that published ports can reach it.

## Known limitations (on purpose)

This is the starting point, not a good answering engine. One shared word is enough to match, so "What is your phone number?" returns the answer about changing your email. It only knows English, and "invoice" does not match "invoices". Later lessons improve it.

## Test it

```bash
docker compose run --rm tests
```

## Project layout

```
sample-app/
├── app/
│   ├── main.py      # FastAPI routes
│   └── faq.py       # FAQ loading + keyword matching
├── data/faqs.json   # the knowledge base
├── tests/           # pytest suite
├── Dockerfile       # multi-stage: base -> test / runtime
└── compose.yaml     # api + tests (profile "test")
```
