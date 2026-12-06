# Video plan

Not started. One short video (8–12 min) per lesson, recorded only after its lesson has been run for real (see [lab-validation.md](lab-validation.md)).

1. **Hook (30 s)**: the question the lesson answers
2. **Trust contract (2 min)**: the four questions
3. **Evidence (5–7 min)**: the commands, live
4. **Wrap-up (1 min)**: what this does *not* protect, and the challenge

| Lesson | Hook | Key moment |
|---|---|---|
| 01 | "This change is invisible to `git diff`, and it just ran on my machine." | Experiment 5 |
| 02 | "Same command, different kernel." | `uname -r`, then the request that prints `200 OK` while being blocked |
| 03 | "It never saw my token. It still got my mail." | `claude mcp list` before and after the deny rule; checking `.git` before Git |
| 04 | "Let's try that hook again." | Experiment 5 inside clone mode |
| 05 | "Keep your editor. Sandbox the execution." | Where each piece runs |
| 06 | "Close the laptop. It keeps working." | Detach, TTL, and the public URL warning |
| 07 | "No API key, and the agent never sees the token." | Denying `api.anthropic.com` while the agent keeps working |

## Recording checklist

- [ ] Run every command on a clean machine first
- [ ] Use a dedicated account and key, with a spending limit
- [ ] Never show real secrets on screen
- [ ] Remove all demo sandboxes: `sbx ls`, `sbx --cloud ls`
