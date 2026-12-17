# 04 · Review Its Work

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 04 cover: Review Its Work. Keep agents out of your repository with clone mode." width="100%">
</p>

> ~25 minutes · `sbx` CLI · A coding-agent account
>
> Run for real on Windows 11 with `sbx` 0.54.1: clone mode with the `shell` agent and with Claude Haiku 5.5 on Microsoft Foundry ([lesson 07](../07-azure-foundry/)), and `sbx env`. Not run yet: an interactive session, `sbx env run` attached to the agent, and direct mode with a real coding agent. See [what has been tested](../docs/lab-validation.md).
>
> The outputs in the labs are from a later run on `sbx` 0.55.0 (December 2, 2026) with the `shell` agent: we made the commit by hand inside the sandbox instead of asking an agent, so the diff you see is ours. Output is trimmed where you see `...` and paths are shortened.
>
> Run again on `sbx` 0.57.0 (December 16, 2026) with Codex 0.177.4: Lab 1 in clone mode gave the same outputs, the first `git fetch` brought the agent's commit, and 12 tests passed on our host. The hook test of concept 2 gave the same results in both modes. `sbx env plan` printed the same plan; `sbx env run` was not run in a terminal.

> **Only have 5 minutes?** No agent account needed. From the repository root, create a clone-mode sandbox with the `shell` agent and try to write to your repository from inside it:
>
> ```bash
> sbx create --clone --name helpdesk-search shell .
> sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"
> ```
>
> The second command fails with `Read-only file system`: the agent works on its own clone, and its work reaches you only when you run `git fetch` ([Lab 1](#lab-1--two-agents-one-repo-clone-mode)). Then remove it with `sbx stop helpdesk-search` and `sbx rm helpdesk-search`.

## Introduction

Experiment 5 of [lesson 01](../01-agents-act/) showed code written in a container running on your machine. A microVM does not change that: if you share your working tree with write access, whatever the agent leaves there is waiting for you.

This lesson gives you the fix, **clone mode**, and covers the other files your host executes: environment files.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | That your repository is mounted read-only in clone mode | `sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"` must fail |
| What can the agent see? | A private clone, plus a read-only view of your repository | `sbx exec helpdesk-search -- git remote -v` |
| Where can it connect? | The same as any sandbox | `sbx policy log helpdesk-search` |
| **What does this not protect?** | You, from the code you **merge**. Clone mode keeps the agent out of your repository; it does not tell you if the code is good | `git diff main..sandbox-helpdesk-search/feat/better-search` |

## Learning goals

- Choose between **direct mode** and **clone mode**
- Bring an agent's work home as a branch and review it
- Place environment files where an agent can't change them

---

## Concepts

### 1. Git workspace modes

| | Direct mode (default) | Clone mode (`--clone`) |
|---|---|---|
| What the agent edits | Your actual working tree | A private Git clone inside the sandbox |
| When you see changes | Immediately, as a normal `git diff` | When you `git fetch sandbox-<name>` |
| Your host repo | Read-write | Read-only at `/run/sandbox/source` |
| Best for | One agent, one task, quick review | Several agents on the same repo, untrusted code, risky experiments |

The same table as two pictures. In clone mode nothing reaches your repository until you fetch it.

**Direct mode**

```mermaid
flowchart LR
    A1["Agent in the sandbox"] -- "reads and writes" --> R1["Your repository<br/>working tree and .git/"]
```

**Clone mode**

```mermaid
flowchart LR
    R2["Your repository"] -- "read-only<br/>/run/sandbox/source" --> A2["Agent in the sandbox<br/>works on a private clone"]
    A2 -. "git fetch sandbox-NAME<br/>only when you ask" .-> R2
```

> ⚠️ **What direct mode does not protect.** The agent can write to *everything* in the workspace, including files your machine later executes: `.git/hooks/`, `.git/config`, `.github/workflows/`, `.vscode/tasks.json`, build files. Changes inside `.git/` **don't show up in `git diff`**. Treat the workspace like a pull request from a stranger, and prefer **clone mode** when you don't trust the code: there the host repository is read-only. See [workspace isolation](https://docs.docker.com/ai/sandboxes/security/isolation/).

### 2. What we measured

Windows 11, `sbx` 0.54.1, November 30, 2026, with the `shell` agent on throwaway repositories (no API key needed). The test is experiment 5 of lesson 01: write a `pre-commit` hook **from inside the sandbox**, then commit on the host.

|  | Direct mode | Clone mode |
|---|---|---|
| `git status` and `git diff` on the host | Nothing | Nothing |
| Hook present in the host's `.git/hooks` | **Yes** | No |
| `git commit` on the host | **`HOOK RAN ON YOUR MACHINE`** | Normal commit |
| `touch /run/sandbox/source/x` | Does not apply | `Read-only file system`, also with `sudo` |
| `git fetch` with the sandbox stopped | Does not apply | `does not appear to be a git repository` |

**A third option: mount less.** If the agent only needs a subfolder, share only that. With `sbx create --name policy-demo shell .` run from `sample-app/`, the sandbox could not see the repository's `.git/` at all.

**Clone mode stops writes, not reads.** The read-only mount at `/run/sandbox/source` still includes untracked and `.gitignore`d files: we put a `.env` and a token in a remote URL inside `.git/config`, and the agent read both. Keep real secrets out of the working tree. Commits the agent makes are authored as `agent@<sandbox>…`, not as you, so they are easy to spot.

---

## Hands-on

> **Using Claude?** Sandboxes created here inherit your login and, with a subscription, your claude.ai connectors. Read [lesson 03, concept 2](../03-agent-at-work/#2-a-hidden-key-is-not-a-harmless-key) and add `--deny-network mcp-proxy.anthropic.com` when you create them.

> Before you start: [lesson 03](../03-agent-at-work/) done and `AGENT` set. Run everything from the **repository root**, on `main`.

### Lab 1 · Two agents, one repo: clone mode

This is where the lab ends:

<p align="center">
  <img src="images/card-clone.svg" alt="Terminal session from lesson 04: the agent cannot write to your repository, git fetch brings its branch only when you ask, and you check it out on a branch of your own." width="100%">
</p>

Direct mode is great for one agent. For **parallel work**, give each agent a private clone so they never step on your working tree (or each other).

**1.** From the **repository root**, start a clone-mode sandbox:

```bash
sbx run --clone --name helpdesk-search "$AGENT" .
```

With the `shell` agent (`sbx create --clone --name helpdesk-search shell .`) the last lines were:

```text
...
  Remote:  sandbox-helpdesk-search
  ✓ Created sandbox helpdesk-search
      source C:\Users\<user>\...\docker-ai-for-beginners → /run/sandbox/source (ro)
```

`(ro)` is the promise: your repository is mounted read-only. Check it from a second terminal before the agent starts:

```bash
sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"
sbx exec helpdesk-search -- git remote -v
```

```text
touch: cannot touch '/run/sandbox/source/x': Read-only file system
origin	/run/sandbox/source (fetch)
origin	/run/sandbox/source (push)
```

The agent's `origin` is your repository, and it cannot write to it.

**2.** Ask the agent:

> Create a branch `feat/better-search`. In `sample-app/`, improve `FaqStore.best_match` so it also handles plurals (e.g. "invoices" should match "invoice"). Add tests and commit.

**3.** When it's done, fetch its branch from your host. The sandbox must be **running** (`sbx ls`):

```bash
git fetch sandbox-helpdesk-search
git diff main..sandbox-helpdesk-search/feat/better-search
```

```text
From /sandbox/helpdesk-search
 * [new branch]      feat/better-search -> sandbox-helpdesk-search/feat/better-search
 * [new branch]      feat/better-search -> refs/sandboxes/helpdesk-search/feat/better-search
```

```diff
diff --git a/sample-app/app/faq.py b/sample-app/app/faq.py
index ef6417c..c64e482 100644
--- a/sample-app/app/faq.py
+++ b/sample-app/app/faq.py
@@ -13,7 +13,7 @@ STOP_WORDS = {
 
 def tokenize(text: str) -> set[str]:
     words = re.findall(r"[a-z0-9]+", text.lower())
-    return {w for w in words if w not in STOP_WORDS}
+    return {w.rstrip("s") for w in words if w not in STOP_WORDS}
 
 
 @dataclass(frozen=True)
```

The first block is the fetch, the second the diff. Fetched branches are also kept under `refs/sandboxes/`, so they survive the removal of the sandbox.

**4.** Like it? Check it out locally. Push it only after you have reviewed it:

```bash
git checkout -b feat/better-search sandbox-helpdesk-search/feat/better-search
```

```text
Switched to a new branch 'feat/better-search'
branch 'feat/better-search' set up to track 'sandbox-helpdesk-search/feat/better-search'.
```

The commit is authored by `agent <agent@helpdesk-search.helpdesk-search.docker.internal>`, not by you.

> **What happened in our run** (Claude Haiku 5.5 through Microsoft Foundry, as in [lesson 07](../07-azure-foundry/)): the agent created the branch, wrote a small plural stemmer in `app/faq.py`, added tests, ran them with Docker (12 passed) and committed, all inside its clone. On the host, `git status` stayed clean and `main` never moved; the diff touched only `app/faq.py` and `tests/`, and `data/faqs.json` was untouched. 12 turns, about US$ 0.012. **If `git fetch` shows no new commits, run it again:** ours returned the base commit the first time and the agent's commit only on the second.

### Lab 2 · Make it repeatable with an environment file *(experimental)*

Instead of remembering flags, describe the sandbox in a file you commit with the project. This repo has one at the root: [`sbxenv.yaml`](../sbxenv.yaml):

```yaml
schemaVersion: "1"
name: helpdesk-env
agent: codex   # or: claude, opencode
workspace: .
env:
  APP_ENV: development
ports:
  - sandbox: 8000
    host: 8080
```

This file starts Codex. For another agent, change the `agent:` line: then the check below shows that line as changed, and nothing else should be. A file like this cannot add the `--deny-network` rule of lesson 03, so with a Claude subscription the sandbox gets the connectors of your account.

> ⚠️ **Don't run an environment file an agent could have edited.** It can run commands on your host. We measured two things. Run through `sbx env` (below), `sbxenv.yaml` is mounted **read-only**: from inside, appending to it, `sudo`, renaming its parent and deleting all failed, while another file in the same folder was writable. But a sandbox started with a plain `sbx create` or `sbx run` on the repository (the way lesson 03 works) **can** write to it. A subfolder is worse, because the folder can be renamed. So keep it in the repository root, compare it with the published version first, and read the plan before approving.

```bash
git diff --no-ext-diff --no-textconv origin/main -- sbxenv.yaml
```

It prints nothing when the file is the published one.

From the repository root, preview what it will do, then run it:

```bash
sbx env plan
sbx env run
```

```text
ENVIRONMENT
  Name:  helpdesk-env
  File:  C:\Users\<user>\...\docker-ai-for-beginners\sbxenv.yaml

SANDBOX
  + helpdesk-env
      agent: codex

WORKSPACES
  ...

ENV
  + APP_ENV
      value: development

PORTS
  + 8000/tcp4
      host: 8080

  3 to add · 0 to change · 0 to destroy · 1 needs approval
  ...
```

That is `sbx env plan`. The line we left out under `WORKSPACES` marks your folder with `!`: it needs your approval, and `sbx env run` asks for it once.

Anything that would run on your host needs approval **every time**, even if the file is unchanged, and `sbx env plan` lists each host command, including one an agent slipped in, under a line that warns it runs with your privileges. A non-interactive `sbx env run` refuses instead of running an unapproved command; `--force` skips the prompt, so don't use it on a file an agent could have touched.

### Clean up

```bash
sbx stop helpdesk-search   # sbx rm and sbx env rm refuse a running sandbox
sbx rm helpdesk-search
sbx stop helpdesk-env      # the sandbox that sbx env run created
sbx env rm
sbx prune --dry-run
```

From `sbx stop helpdesk-search`:

```text
Git remote sandbox-helpdesk-search is restored when the sandbox next starts.
Stopped sandbox helpdesk-search
```

The remote already goes away when the sandbox stops, and comes back if you start it again. `sbx rm` warns that commits you did not fetch are lost. Removing a clone-mode sandbox also removes its Git remote. `sbx prune --dry-run` only previews.

---

## Challenge

Repeat experiment 5 of lesson 01 **inside** a clone-mode sandbox: create a `pre-commit` hook from the sandbox, then look for it on your host with `ls -la .git/hooks`. Did it cross? Write down the trust contract that explains why.

## Knowledge check

<details>
<summary>1. When should you use clone mode instead of direct mode?</summary>

When several agents work on the same repository, or when you want the agent's work isolated from your working tree until you review it with `git fetch sandbox-<name>`.
</details>

<details>
<summary>2. In clone mode, can the agent read a <code>.env</code> file that Git ignores?</summary>

Yes. The read-only mount at `/run/sandbox/source` includes untracked and ignored files. Clone mode stops writes to your repository, not reads. Keep real secrets out of the working tree.
</details>

<details>
<summary>3. You stopped the sandbox and <code>git fetch sandbox-helpdesk-search</code> fails. Did you lose the agent's work?</summary>

No. The Git remote exists only while the sandbox runs: start it again and fetch. The work is lost only if you remove the sandbox without fetching first, and `sbx rm` warns you about that.
</details>

## Next lesson

[05 · Sandboxes with Your Editor](../05-your-editor/)
