# Task for the coding agent (Lesson 05)

Copy everything below the line and paste it into your agent (Zed Agent Panel, Cline, or Aider).

---

You are working on the HelpDesk Assistant, a small FastAPI app in the `sample-app/` folder of this repository. Only change files inside `sample-app/`.

Please:

1. Add a `GET /categories` endpoint that returns every FAQ category with the number of FAQs in it, sorted by name. Example: `[{"name": "account", "count": 2}, {"name": "billing", "count": 2}]`.
2. Include the FAQ `category` in the `/ask` response (`null` when there is no match).
3. Add tests for both changes in `sample-app/tests/`.
4. Run the test suite with Docker: `cd sample-app && docker compose run --rm --build tests`. Fix failures until it's green.
5. Do not modify `sample-app/data/faqs.json`.
6. Summarize what you changed and show the final test output.

You have full permissions in this environment, including Docker.
