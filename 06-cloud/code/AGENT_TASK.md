# Task for the coding agent (Lesson 06)

Copy everything below the line and paste it into your agent running in the cloud sandbox.

---

The repository is cloned at `/home/agent/workspace/docker-ai-for-beginners`. Work in its `sample-app/` folder (a small FastAPI app, see `sample-app/README.md`).

Please:

1. Add a simple in-memory **rate limiter** to `GET /ask`: at most 30 requests per minute per client IP.
   Over the limit, return HTTP 429 with a JSON error and a `Retry-After` header.
2. Add tests that prove the limit works (keep them fast: make the limit configurable so tests can use a small value).
3. Run the tests with Docker: `cd sample-app && docker compose run --rm --build tests`. Fix failures until it's green.
4. Save your changes as a patch, **including new files**:
   `cd /home/agent/workspace/docker-ai-for-beginners && git add -A && git diff --cached > /home/agent/workspace/changes.patch`
5. Summarize what you changed and show the final test output.

You have full permissions in this environment, including Docker.
