# 01 · Agents Act: Why a Container Is Not Enough

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Cover of lesson 01, Agents Act: Why a Container Is Not Enough. See, in five experiments, why a container is not enough." width="100%">
</p>

> ~20 minutes · Docker only · No API key, no `sbx`, no agent

> **Only have 5 minutes?** Do [Experiment 5](#experiment-5--a-change-that-git-does-not-show-you). It needs only Docker and Git, takes about two minutes, and shows why this course exists: a container changes your repository, `git diff` shows nothing, and your next commit runs its code on your machine.

## Introduction

A workload runs the code you gave it. A coding agent **decides** what to run, what to read and what to change. As Docker put it when presenting its new direction: ["agents aren't workloads. Agents are actors."](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/)

In this lesson you play the agent. You will run five small experiments with plain containers and see, with your own eyes, what they protect and what they don't. No AI is involved: if a shell command can do it, an agent can do it too.

## Trust contract

Every lesson in this course answers the same four questions, and shows you how to check each answer.

| Question | Answer for a plain container | Check it |
|---|---|---|
| What am I trusting? | The kernel that all containers share | Experiment 1 |
| What can the agent see? | What you mount and the variables you pass | Experiments 2 and 5 |
| Where can it connect? | Anywhere, unless you say otherwise | Experiment 3 |
| **What does this not protect?** | Everything you mount, and your whole Docker engine if you mount its socket | Experiments 4 and 5 |

## Learning goals

- Explain the difference between isolating a workload and containing an actor
- Show what a plain container shares with its host
- Demonstrate why mounting the Docker socket or a Git repository is risky
- Use the four questions of the trust contract

---

## Hands-on

> The outputs below were captured on Windows 11 with Docker Desktop (Engine 29, WSL 2) in November 2026. Yours will differ in versions and IDs.
>
> On Windows use Git Bash and run `export MSYS_NO_PATHCONV=1` first, so it doesn't rewrite the container paths. Work in a folder on a real drive, such as your user folder: from Git Bash's `/tmp`, experiment 5 mounts an empty folder.

### Experiment 1 · One kernel for everyone

```bash
docker run --rm alpine:3.22 uname -r
docker info --format '{{.KernelVersion}}'
```

```text
6.6.87.2-microsoft-standard-WSL2
6.6.87.2-microsoft-standard-WSL2
```

The container and the engine report the **same kernel**. A container is a process with a restricted view, not a separate machine. (On Windows and macOS that kernel belongs to Docker Desktop's VM. On Linux it is your own.)

### Experiment 2 · Secrets you pass are secrets it has

```bash
docker run --rm -e DEMO_API_KEY=not-a-real-key alpine:3.22 printenv DEMO_API_KEY
```

```text
not-a-real-key
```

An agent needs a model key to work. Passed this way, anything that runs in the container can read it and send it somewhere.

### Experiment 3 · The network is open by default

```bash
docker run --rm alpine:3.22 wget -q -O /dev/null -T 10 https://example.com && echo reached
docker run --rm --network none alpine:3.22 wget -q -O /dev/null -T 5 https://example.com
```

```text
reached
wget: bad address 'example.com'
```

It is all or nothing. An agent needs *some* network (its model, a package registry) and you want to choose which.

### Experiment 4 · The Docker socket is the whole engine

Agents need to build images and run tests, so it is tempting to mount the socket. Start a harmless neighbor, then look at it from inside another container:

```bash
docker run -d --rm --name trust-demo-neighbor alpine:3.22 sleep 300
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock docker:cli docker ps --filter name=trust-demo-neighbor --format '{{.Names}}'
docker rm -f trust-demo-neighbor
```

```text
trust-demo-neighbor
```

The container sees **your** containers. With the same socket it could stop them, read their variables, or start a new one with any folder of your disk mounted.

### Experiment 5 · A change that Git does not show you

<p align="center">
  <img src="images/card-hook.svg" alt="Terminal session from lesson 01: a container writes a Git hook, git status and git diff print nothing, and the next commit prints HOOK RAN ON YOUR MACHINE." width="100%">
</p>

This is the most important one. Create a **throwaway** repository and let a container write to it, as an agent would:

```bash
mkdir trust-demo && cd trust-demo
git init -q && git -c user.name=demo -c user.email=demo@example.com commit -q --allow-empty -m start
docker run --rm -v "$PWD:/work" -w /work alpine:3.22 sh -c 'printf "#!/bin/sh\necho HOOK RAN ON YOUR MACHINE\n" > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit'
git status --short
git diff --stat
```

`git status` and `git diff` print **nothing**. Now commit, as you would after reviewing an agent's work:

```bash
git -c user.name=demo -c user.email=demo@example.com commit --allow-empty -m demo
```

```text
HOOK RAN ON YOUR MACHINE
[master 179d6ff] demo
```

The code was written inside a container and **ran on your machine**, with your permissions. Reviewing the diff did not help. (Your branch may be called `main`.)

Clean up:

```bash
cd .. && rm -rf trust-demo
```

## What you learned

The five experiments in one picture. Each arrow is something a plain container lets the agent do:

```mermaid
flowchart LR
    subgraph C["A plain container"]
        A["The agent<br/>(you, in this lesson)"]
    end
    subgraph H["Your machine"]
        K["Kernel"]
        S["Secrets you pass in"]
        N["Any network destination"]
        E["Your Docker engine"]
        G["Your repository, .git/ included"]
    end
    A -- "1 · shares it" --> K
    A -- "2 · can read them" --> S
    A -- "3 · can reach it" --> N
    A -- "4 · controls it through the socket" --> E
    A -- "5 · leaves code that runs later" --> G
```

| You want | A plain container gives you | What the next lessons add |
|---|---|---|
| A real boundary | A shared kernel | A microVM with its own kernel (02) |
| A way to build and test | Your engine, through the socket | A private Docker daemon (02) |
| Limited network | All or nothing | A policy for each destination (02) |
| Keys the agent can use but not read | Plain variables | A proxy that injects them (03) |
| Changes you can review | Invisible files in `.git/` | Clone mode (04) |

Note the last row: **a stronger sandbox does not fix experiment 5 by itself.** If you share your working tree with write access, the problem is the sharing. Lesson 04 is about that.

## Challenge

Pick an agent setup you already use: an editor extension, a CLI, a container. Write its trust contract: four questions, four answers, and **a command that proves each answer**. If you can't find the command, you found something you were assuming.

## Knowledge check

<details>
<summary>1. Why is "agents aren't workloads" more than a slogan?</summary>

A workload executes instructions you chose. An agent chooses them, often after reading text you don't control. You can't review in advance what it will do, so you limit what it *can* do.
</details>

<details>
<summary>2. Why is mounting the Docker socket into an agent's container risky?</summary>

Because it gives the agent control of your engine: it can see, stop and create containers, including one with your disk mounted.
</details>

<details>
<summary>3. Why didn't <code>git diff</code> show the hook?</summary>

Git does not track the contents of `.git/`. Hooks and local configuration live there, and Git executes them on your machine.
</details>

## Resources

- [Meet the New Docker: Built to Run on Trust](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) (Docker blog, November 19, 2026)
- [Docker Sandboxes vs. Containers: Key Differences](https://www.docker.com/blog/docker-sandboxes-vs-containers/) (Docker blog, November 5, 2026)
- [Docker Sandboxes security model](https://docs.docker.com/ai/sandboxes/security/)

## Next lesson

[02 · Your First Sandbox](../02-first-sandbox/)
