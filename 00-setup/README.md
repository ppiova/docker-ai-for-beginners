# 00 · Course Setup

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 00 cover: Course Setup. Install the tools and run the sample app." width="100%">
</p>

Welcome! This lesson gets your machine ready and explains how the course works. It takes about 15 minutes.

> **Only have 5 minutes?** If Docker and `sbx` are already installed, run the three commands of [section 4](#4-check-everything-works), then the [five-minute script](../README.md#see-it-in-five-minutes) of the README. You are ready for lesson 01.

## How this course works

<p align="center">
  <img src="../images/course-map.svg" alt="The course map: twelve lessons in order, colored by pillar, each with what it needs: 00 Setup, 01 Agents act, 02 Your first sandbox, 03 An agent at work, 04 Review its work, 05 Sandboxes with your editor, 06 Cloud Sandboxes, 07 Your model in Azure, 08 The image, 09 Local models, 10 Tools with MCP, 11 Your trust contract." width="100%">
</p>

- Each lesson lives in its own folder (`00-setup`, `01-agents-act`, ...).
- Lessons start with **concepts**, then a **hands-on** section with commands you can copy and paste.
- Code for each lesson is in its `code/` folder. The shared app lives in [`sample-app/`](../sample-app/).
- Each lesson ends with a **challenge** and a short **knowledge check**.

## 1. Get the code

```bash
git clone https://github.com/ppiova/docker-ai-for-beginners.git
cd docker-ai-for-beginners
```

> Fork it first if you want to push your challenge solutions to your own GitHub account.

## 2. Install the tools

You need different tools depending on the module. Install what you need now, or come back later.

| Tool | Needed for | Install |
|---|---|---|
| **Docker Desktop** (or Docker Engine on Linux) | Lessons 01, 02, 08, 10 and 11, and the sample app | [docs.docker.com/get-docker](https://docs.docker.com/get-docker/) |
| **`sbx` CLI** (Docker Sandboxes) | Lessons 02 to 07 and 09 to 11 | See below |
| **Git** | Everything | [git-scm.com](https://git-scm.com/) |
| **Python 3** (optional) | Cost calculator in lesson 06 | [python.org](https://www.python.org/downloads/) |
| **An editor** | Everything. Lesson 05 covers Zed and VS Code | [zed.dev](https://zed.dev/) · [code.visualstudio.com](https://code.visualstudio.com/) |

### Install `sbx` (Docker Sandboxes)

You **don't** need Docker Desktop to use `sbx`. Local sandboxes need hardware virtualization; cloud sandboxes don't.

**macOS** (Sonoma 14+, Apple silicon):

```bash
brew trust docker/tap
brew install docker/tap/sbx
```

**Windows 11** (64-bit Intel/AMD). First enable Windows Hypervisor Platform from an **elevated** PowerShell, then install:

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -All
winget install -h Docker.sbx
```

```text
Found Docker Sandboxes [Docker.sbx] Version 0.55.0
...
Successfully verified installer hash
Starting package install...
Successfully installed
```

That is `winget` on our machine (the second command). Open a **new** terminal afterwards: the ones already open don't find `sbx` yet.

On both Windows 11 machines where we ran the course, Windows reported the Hypervisor Platform feature as disabled and local sandboxes worked anyway. If you are not sure about yours, ask `sbx`: under `PLATFORM`, `sbx diagnose` must show `Virtualization` as supported.

**Ubuntu 24.04+** (x86_64 or arm64). Check KVM, add your user to the `kvm` group, install:

```bash
lsmod | grep kvm
sudo usermod -aG kvm $USER
newgrp kvm
curl -fsSL https://get.docker.com | sudo REPO_ONLY=1 sh
sudo apt install docker-sbx
```

The lessons target **`sbx` 0.55 or later**, the version of the latest runs. If you upgraded from an older version, run `sbx setup ssh` again.

> Windows: the labs use bash syntax. Use Git Bash for the multi-line commands, or type them on one line in PowerShell. The lesson 02 script also comes as `.ps1`.

Then sign in with your Docker account (opens a browser):

```bash
sbx login
```

```text
  Your one-time device confirmation code is: XXXX-XXXX
  Complete sign-in in your browser, then return to this terminal.
  Open this URL to sign in: https://login.docker.com/activate?user_code=XXXX-XXXX

  Waiting for authentication...
  Signed in as <your-docker-id>.
```

The code and the name are yours; we replaced ours.

> Running inside a VM? Local sandboxes need **nested virtualization**. If you can't enable it, you can still do lessons 01 and 08, and lesson 06 (Cloud Sandboxes).

## 3. Accounts and API keys

| What | Needed for | Notes |
|---|---|---|
| **Docker account** (free) | Everything | [hub.docker.com/signup](https://hub.docker.com/signup) |
| **A model provider for your coding agent** | Lessons 03–06 | Use **Claude Code, Codex, OpenCode** or another supported agent. See [supported agents](https://docs.docker.com/ai/sandboxes/agents/) |
| **Docker Agentic Platform** (pay-as-you-go) | Lesson 06 only (optional) | New signups until **January 31, 2027** get $250 in compute credit. **A credit card is required** and is charged for usage beyond the credit: [terms](https://www.docker.com/c/sbx-promo/) |

> **Never paste API keys into files in this repo.** In lesson 03 you'll store them with `sbx secret set`, so agents never see the real value.

## 4. Check everything works

> The outputs in this section were captured on Windows 11 with Docker Desktop 4.78 and `sbx` 0.55.0, on December 1 and 2, 2026. Your versions will differ.

```bash
docker version
docker compose version
sbx version
```

```text
Client:
 Version:           29.5.3
...
Server: Docker Desktop 4.78.0 (229452)
 Engine:
  Version:          29.5.3
...
Docker Compose version v5.1.4
sbx version v0.55.0 4e3a1998da25c1634f14e4c6ddc6ccefc9904449 (build 46438929366.1)
```

Then run the sample app:

```bash
cd sample-app
docker compose up --build
```

```text
...
 Container sample-app-api-1 Started 
api-1  | INFO:     Started server process [1]
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

`0.0.0.0` is the address inside the container. On your machine the API only listens on `127.0.0.1`.

Open <http://localhost:8000/docs>. You should see the **HelpDesk Assistant** API:

![The HelpDesk Assistant API page, with the GET / and GET /ask endpoints](images/api-docs.png)

Press `Ctrl+C` in the terminal to stop it.

Run its tests in a container:

```bash
docker compose run --rm tests
```

```text
...
....                                                                     [100%]
4 passed in 0.54s
```

## You're ready

| If you want to... | Go to |
|---|---|
| See what a container does and does not protect (no API key) | [01 · Agents Act](../01-agents-act/) |
| Go straight to sandboxes | [02 · Your First Sandbox](../02-first-sandbox/) |
