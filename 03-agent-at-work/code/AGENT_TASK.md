# Task for the coding agent (Lesson 03)

Copy everything below the line and paste it into your agent.

---

You are working on the HelpDesk Assistant, a small FastAPI app in the `sample-app/` folder of this repository (see `sample-app/README.md`). Only change files inside `sample-app/`.

Please:

1. Add a `GET /health` endpoint that returns `{"status": "ok"}`.
2. Add a `GET /faqs` endpoint that lists all FAQs (`id`, `category`, `question`).
   It accepts an optional `category` query parameter to filter results.
   Unknown categories return an empty list, not an error.
3. Add tests for both endpoints in `sample-app/tests/`.
4. Run the full test suite **with Docker**: `cd sample-app && docker compose run --rm --build tests`.
   Fix anything that fails and run it again until it is green.
5. Do not modify `sample-app/data/faqs.json`.
6. Don't commit. I'll review the diff myself.
7. When you're done, summarize what you changed and show the final test output.

You have full permissions in this environment, including Docker. You don't need to ask before running commands.
