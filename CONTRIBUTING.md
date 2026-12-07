# Contributing

Thanks for helping make **Docker AI for Beginners** better!

## Ways to help

- **Report a broken command.** Docker's AI tools ship fast and flags change. Open an issue with the lesson number, the command, your OS, and the output of `sbx version` / `docker version`.
- **Tell us what worked (and what didn't).** Real-world feedback on Sandboxes, agents and editors is gold. Share it in [Discussions](https://github.com/ppiova/docker-ai-for-beginners/discussions), where questions go too.
- **Fix typos and improve explanations.** Small PRs are welcome.
- **Translate.** Each lesson has `README.md` (English) and `README.es.md` (Spanish). New languages go next to them as `README.<lang>.md`.
- **Propose a lesson.** Open an issue first so we can agree on scope.

## Lesson format

Every lesson folder follows the same layout:

```
NN-lesson-name/
├── README.md        # English lesson
├── README.es.md     # Spanish lesson
├── code/            # everything the learner runs
└── images/          # diagrams (optional, Mermaid in the README is preferred)
```

And every lesson README follows the same sections:

1. **Introduction**: what and why, in 2–3 paragraphs
2. **Trust contract**: the four questions, each answer with a command that checks it. "What does this not protect?" is mandatory
3. **Learning goals**: 3–5 bullet points
4. **Concepts**: with at least one diagram
5. **Hands-on**: numbered steps, every command copy-pasteable
6. **Challenge**: an exercise without the full solution
7. **Knowledge check**: 3–5 quick questions with collapsible answers
8. **Resources**: official docs first
9. **Next lesson**

## Writing guidelines

- Prefer **official commands from docs.docker.com**. If something is experimental, say so.
- **Never show output nobody captured.** Paste what you really got, and say on which system. If a step was not run, say so in [docs/lab-validation.md](docs/lab-validation.md).
- One topic: attack demos, signed kits and team environments are out of scope for this course.
- Every command must run as-is. Use placeholders like `<sandbox-name>` only when unavoidable.
- Never put real secrets in examples. Use `sbx secret set` and placeholders.
- Keep the English and Spanish versions in sync in the same PR when you can. If you can't, open an issue so someone else can.

## Pictures

- **Diagrams** are Mermaid, written in the lesson.
- **Terminal cards** (`card-*.svg`, in `images/` or a lesson's `images/`) are generated: edit [`scripts/make_cards.py`](scripts/make_cards.py) and run it. They show real output only, with where and when it ran in the caption.
- **Lesson covers, the course map, the how-it-works picture and the social preview** are generated too: edit [`scripts/make_images.py`](scripts/make_images.py) and run it. Each picture except the social preview has an English and a Spanish file (`.es.svg`), and every `<img>` has alt text in the language of its page.
- **Screenshots** are for graphical steps only. Text that a learner may want to copy stays as text.

## Testing the sample app

```bash
cd sample-app
docker compose run --rm --build tests
```

## Checks that CI runs

```bash
python3 scripts/check_docs.py            # relative links, anchors, EN/ES command parity
python3 scripts/check_sbx_commands.py .  # needs the sbx CLI, no login
```

Be respectful: see the [Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md).
