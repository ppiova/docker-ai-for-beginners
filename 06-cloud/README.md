# 06 · Cloud Sandboxes: Start on Your Laptop, Finish in the Cloud

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 06 cover: Cloud Sandboxes. Start on your laptop, finish in the cloud." width="100%">
</p>

> ~45 minutes · `sbx` CLI 0.54+ · Docker Agentic Platform (pay-as-you-go) · Any supported agent

> **$250 in free Cloud Sandboxes credit.** New signups until **January 31, 2027** get $250 of compute credit, one per account. **A credit card is required at signup and is charged for usage beyond the credit.** That's roughly **1,700+ hours** of the default sandbox size. Grab it at **[docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/)** before you start this lesson.

> **Only have 5 minutes?** The labs need the paid account. Read [Local vs cloud at a glance](#1-local-vs-cloud-at-a-glance) and [Local or cloud?](#local-or-cloud) to decide whether you need it.

## Introduction

Local sandboxes (lessons [02](../02-first-sandbox/) to [05](../05-your-editor/)) are free and great. But sometimes your laptop isn't the right place for an agent:

- The task takes **hours**, and you want to close the lid and go home.
- You want to run **several agents in parallel** without melting your CPU.
- Your machine **can't do local virtualization** (a corporate VM, an older machine, a locked-down laptop).
- You want to **share a running preview** with a teammate through a URL.

**Cloud Sandboxes** run the same microVM sandboxes on **Docker-managed infrastructure**. Same `sbx` CLI, just add `--cloud`. And with `sbx move`, a sandbox can **travel** between your laptop and the cloud.

> ⚠️ Not yet run end to end on a real sandbox: see [what has been tested](../docs/lab-validation.md).

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | Docker's infrastructure, instead of your machine | `sbx --cloud diagnose` |
| What can the agent see? | Only what you clone or copy into the sandbox | `sbx --cloud exec helpdesk-cloud ls /home/agent/workspace` |
| Where can it connect? | Where the **cloud** policy allows. Local rules do not apply | `sbx --cloud policy ls` |
| **What does this not protect?** | Your bill, your code leaving your machine, and any port you publish: its URL is **public** | `sbx --cloud ls` and `sbx --cloud port ls helpdesk-cloud` |

## Learning goals

By the end of this lesson you will be able to:

- Explain when to use a **cloud** sandbox vs a **local** one, and what's different
- Activate cloud access, sign in, and check it with `sbx --cloud diagnose`
- Create, attach to, detach from, and remove cloud sandboxes
- Control **lifetime and cost** with `--ttl`, `--on-timeout`, sizes and stop/resume
- Expose a service through a **public HTTPS URL**
- **Move** a sandbox from your laptop to the cloud and back with `sbx move`

---

## Concepts

### 1. Local vs cloud at a glance

| | Local sandbox | Cloud sandbox |
|---|---|---|
| Compute | Your machine | Docker-managed (`linux/amd64`, `linux/arm64`) |
| Workspace | Mounts host folders (direct or clone mode) | **No host access**: clone a repo or `sbx --cloud cp` files |
| Ports | `localhost:<port>` on your machine | A **public HTTPS URL** |
| Secrets | Local store (`sbx secret …`) | **Separate** cloud store (`sbx --cloud secret …`) |
| Network policy | Local rules, plus your account policy | Your account policy plus per-sandbox rules (no HTTP method/path rules). **The account policy also applies to local sandboxes** |
| Lifetime | Until you remove it | **Expires** (default 1 hour, extendable up to 24 h) |
| Cost | Free | Pay-as-you-go compute, per second |

> **Key idea:** `--cloud` switches the **backend**. `sbx ls` and `sbx --cloud ls` show different sandboxes; secrets and templates are **not shared** between them. Network policy is the exception: see Lab 0.

### 2. Lifetime: TTL and timeout actions

Cloud sandboxes expire so you don't pay for forgotten work. You choose what happens at expiration:

```mermaid
stateDiagram-v2
    [*] --> Running: sbx --cloud create / run
    Running --> Stopped: TTL expires<br/>(--on-timeout stop)
    Running --> Running: TTL expires<br/>(--on-timeout restart)
    Running --> [*]: TTL expires<br/>(--on-timeout delete)
    Running --> Stopped: sbx --cloud stop
    Stopped --> Running: sbx --cloud attach<br/>(new TTL period)
    Running --> [*]: sbx --cloud rm
    Stopped --> [*]: sbx --cloud rm
    note right of Stopped: No compute charge<br/>while stopped
```

- Default TTL: **1 hour**. Extend with `sbx --cloud ttl +30m <name>`. The service sets how far you can extend: at launch it was **24 h** from creation, and `sbx --cloud ttl --help` shows the limit today.
- Since `sbx` 0.57.0, `--ttl none` at creation gives a sandbox with no deadline. A running sandbox is billed until you stop or remove it, so use it with care.
- If you don't pick `--on-timeout`, the server **stops** sandboxes that can be resumed and **deletes** the rest. When your work matters, set `--on-timeout stop` explicitly.

### 3. Sizes and cost

| Size | vCPU | Memory | Price / hour* | Hours for the $250 credit |
|---|---|---|---|---|
| micro | 1 | 2 GiB | $0.07 | ~3,571 |
| **small** (default) | 2 | 4 GiB | $0.14 | ~1,786 |
| medium | 4 | 8 GiB | $0.28 | ~893 |
| large | 8 | 16 GiB | $0.56 | ~446 |
| xl | 16 | 32 GiB | $1.12 | ~223 |

\* *Launch prices (September 2026). Compute is metered **per second**; stopped sandboxes, volumes and egress are free. Your LLM provider bills model usage separately. Check [current pricing](https://www.docker.com/blog/introducing-cloud-sandboxes-start-on-your-laptop-finish-in-the-cloud/).*

Since `sbx` 0.57.0 you pick a size by name with `--type`, for example `sbx --cloud create --type medium --name helpdesk-cloud claude`. Use `--type` or explicit CPU and memory, not both. This comes from the [0.57.0 release notes](https://github.com/docker/sbx-releases/releases/tag/v0.57.0); we have not run it.

Estimate your own scenario with [`code/cost.py`](code/cost.py):

```bash
python3 06-cloud/code/cost.py --size small --hours 2 --sandboxes 5
# 5 x small (2 vCPU, 4 GiB) for 2 h = $1.40
```

### 4. Moving between laptop and cloud

```mermaid
flowchart LR
    subgraph L["Local"]
        A["sandbox helpdesk-mobile<br/>files in /home/agent/workspace"]
    end
    subgraph C["Cloud"]
        B["moved-helpdesk-mobile-xxxx<br/>(new ID, same files)"]
    end
    A -- "sbx move helpdesk-mobile --to cloud" --> B
    B -- "sbx move &lt;name&gt; --to local" --> A
```

`sbx move` copies a **filesystem snapshot** and creates a new sandbox on the other side. It is **not** a live migration:

| Moves | Doesn't move |
|---|---|
| Files in the sandbox filesystem (e.g. `/home/agent/workspace`) | Host-mounted workspaces and clone-mode volumes |
| Installed packages, tools, Docker images inside the sandbox | Running processes, memory, open sockets |
| Credentials an agent wrote to files ⚠️ | Managed secrets, local network rules |

> ⚠️ Because host folders don't move, a sandbox you plan to move should keep its code **inside** the sandbox (a *mountless* sandbox with a cloned repo). That's what you'll build in Lab 3.

---

## Hands-on

### Lab 0 · Activate cloud access

**1.** Claim the credit at [docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/), then open the [Docker Agentic Platform Console](https://agentic-platform.docker.com/) and activate the **pay-as-you-go** plan with your **personal** Docker account.

**2.** Make sure your `sbx` is recent enough (0.54+), sign in with the **same** account, and check access:

```bash
sbx version
sbx login
sbx --cloud diagnose
```

**3.** Set a sensible default network policy for your cloud sandboxes (common dev services allowed, the rest blocked):

```bash
sbx --cloud policy init balanced
```

> ⚠️ **This changes more than the cloud.** Account-level `sbx --cloud policy` commands edit your Docker governance policy, and Docker's [documentation](https://docs.docker.com/ai/sandboxes/cloud/network-policy/) says that policy "also applies to local sandboxes". We have not run this step. After it, check your local rules with `sbx policy ls`.

### Lab 1 · Your first cloud sandbox

**1.** Store your agent's credential in the **cloud** secret store (local secrets don't carry over). Set `AGENT` as in lesson 03 and use the matching service name in these commands.

```bash
# OpenAI account sign-in (OAuth)...
sbx --cloud secret set openai --oauth
# ...or an API key
sbx --cloud secret set openai
```

**2.** Create a sandbox **without attaching**. Give it a 2-hour TTL that **stops** (not deletes) at expiration, and allow GitHub so it can clone the repo:

```bash
sbx --cloud create --name helpdesk-cloud \
  --ttl 2h --on-timeout stop \
  --allow-network github.com:443 \
  "$AGENT"
```

**3.** Cloud sandboxes can't see your disk, so clone the course repo **inside** it:

```bash
sbx --cloud exec helpdesk-cloud git clone \
  https://github.com/ppiova/docker-ai-for-beginners.git \
  /home/agent/workspace/docker-ai-for-beginners
```

**4.** Attach to the agent and paste the task from [`code/AGENT_TASK.md`](code/AGENT_TASK.md) (a rate limiter for `/ask`, with tests run in Docker):

```bash
sbx --cloud attach helpdesk-cloud
```

**5.** Now the magic: press **`Ctrl+\`** to **detach**. The agent keeps working in the cloud. Close your laptop if you want.

**6.** Check on it later:

```bash
sbx --cloud ls
sbx --cloud ttl helpdesk-cloud         # how long until it expires?
sbx --cloud ttl +30m helpdesk-cloud    # need more time? extend it
sbx --cloud attach helpdesk-cloud      # jump back in
```

**7.** When it's done, bring the result home as a patch and apply it on a clean branch (a patch made from `main` may not apply on top of the changes from lessons 03 and 05):

```bash
git switch -c lab-06 main
sbx --cloud cp helpdesk-cloud:/home/agent/workspace/changes.patch ./changes.patch
git apply --check changes.patch && git apply changes.patch
git diff --stat
```

> **Known limitation:** inside cloud sandboxes, `docker exec`, `docker compose exec` and **healthchecks** can hit the sandbox VM's filesystem instead of the container's. That's why the task uses `docker compose run` (the container's main command), which works correctly. See [Docker exec and healthchecks](https://docs.docker.com/ai/sandboxes/cloud/usage/#docker-exec-and-healthchecks).

### Lab 2 · Share a live preview with a public URL

**1.** Ask the agent (attached) to start the API:

> Run `cd sample-app && API_BIND=0.0.0.0 docker compose up -d --build api` and confirm it answers on port 8000.

**2.** Expose the sandbox port:

```bash
sbx --cloud port publish helpdesk-cloud 8000
```

The command prints a **public HTTPS URL**. Open `<url>/docs` and share it with a teammate.

**3.** Treat that URL as **public**: anyone with the link can reach it. Remove it when you're done:

```bash
sbx --cloud port unpublish helpdesk-cloud 8000
```

### Lab 3 · Start on your laptop, finish in the cloud

**1.** Create a **mountless** local sandbox (no host folder, so everything lives inside it) and clone the repo there:

```bash
sbx create --name helpdesk-mobile "$AGENT"
sbx exec helpdesk-mobile git clone \
  https://github.com/ppiova/docker-ai-for-beginners.git \
  /home/agent/workspace/docker-ai-for-beginners
```

**2.** Start working locally. Attach and ask the agent for something small, e.g. *"In `docker-ai-for-beginners/sample-app`, add two new FAQs about shipping to `data/faqs.json` and a test that checks they are found."*

```bash
sbx run --name helpdesk-mobile
```

**3.** Time to leave the office. Make sure the cloud has the agent's credential (Lab 1), then **move** the sandbox:

```bash
sbx move helpdesk-mobile --to cloud --ttl 4h --on-timeout stop
```

The CLI warns you about what doesn't transfer (local network rules, managed secrets). Read the warnings!

**4.** Find your sandbox in the cloud (the destination is named `moved-helpdesk-mobile` plus a short unique suffix) and continue:

```bash
sbx --cloud ls
sbx --cloud attach <cloud-sandbox-name>
```

The files, installed tools and Docker images are all there. Only running processes restart.

**5.** Back home? Move it back to your laptop:

```bash
sbx move <cloud-sandbox-name> --to local --name helpdesk-back
sbx run --name helpdesk-back
```

> ⚠️ **Watch out for:**
> - **Architecture:** a move doesn't convert between `amd64` and `arm64`. Moving from an Apple silicon Mac needs `arm64` in your cloud account. For cloud → local, create cloud sandboxes with `--platform` matching your machine.
> - **Credentials written to files** (for example, by an interactive sign-in inside the sandbox) travel **with** the snapshot. Remove them before moving if you don't want them copied.
> - **Disk:** a cloud → local move can need up to 32 GiB of temporary space.

### Lab 4 · Cloud environment files *(experimental, optional)*

Describe the cloud sandbox in a file, like you did locally in lesson 04. See [`code/cloud.sbxenv.yaml`](code/cloud.sbxenv.yaml).

> Remember the rule from lesson 04: environment files can run commands on your host, so never run one from a folder an agent could write to. A local sandbox mounts this repository, so take the **published** version and run it from outside the workspace:

```bash
git show origin/main:06-cloud/code/cloud.sbxenv.yaml > ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env plan   ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env create --ttl 2h --on-timeout delete ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env run    ~/helpdesk-cloud.sbxenv.yaml
```

### Clean up (and stop paying)

```bash
sbx --cloud ls                         # what's still running?
sbx --cloud stop helpdesk-cloud        # pause: no compute charge while stopped
sbx --cloud rm helpdesk-cloud          # delete for good
sbx --cloud stop <cloud-sandbox-name>
sbx --cloud rm <cloud-sandbox-name>
sbx stop helpdesk-mobile helpdesk-back   # sbx rm refuses a running local sandbox
sbx rm helpdesk-mobile helpdesk-back
sbx --cloud env rm ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud secret rm openai           # the credential stored in Lab 1
rm changes.patch && git switch main     # the patch and the branch of Lab 2
```

Then check your usage and remaining credit in the Console: [Usage & billing](https://agentic-platform.docker.com/usage) (it can take up to 48 h to update).

---

## Local or cloud?

| Situation | Pick |
|---|---|
| Quick task, your machine supports local sandboxes | Local (free) |
| You need a GPU, USB device or other host hardware | Local |
| Long-running task, you want to disconnect | Cloud |
| Several agents in parallel | Cloud |
| Your machine can't run local VMs | Cloud |
| Share a running preview via URL | Cloud |
| Start fast locally, then hand off | Local → cloud with `sbx move` |

## Challenge

**Fan out.** Create **three** cloud sandboxes (`--ttl 1h --on-timeout delete`), each with the repo cloned inside. Give each agent a different improvement for the HelpDesk Assistant (for example: fuzzy search, a `/feedback` endpoint, a Spanish FAQ set) and **detach** from all three.

1. Before you start, estimate the cost with `code/cost.py`.
2. When they finish, bring back the three patches and compare them.
3. Check the real usage in the Console. How close was your estimate?

## Knowledge check

<details>
<summary>1. You stored your OpenAI key with <code>sbx secret set openai</code>. Why does your cloud sandbox still ask for credentials?</summary>

Local and cloud use **separate** secret stores. Store it again with `sbx --cloud secret set openai`.
</details>

<details>
<summary>2. You created a cloud sandbox without <code>--ttl</code> or <code>--on-timeout</code>. What happens after an hour?</summary>

The default TTL (1 hour) expires and the server **stops** the sandbox if it can be resumed, otherwise it **deletes** it. Set `--on-timeout stop` explicitly when the work matters.
</details>

<details>
<summary>3. You moved a direct-mode sandbox (with your project folder mounted) to the cloud. Where's your code?</summary>

Not there. Host-mounted workspaces **don't move**. Only the sandbox's own filesystem does. Use a mountless sandbox with the repo cloned inside, or copy files with `sbx --cloud cp`.
</details>

<details>
<summary>4. Are you charged while a cloud sandbox is stopped?</summary>

No. Compute is metered per second **while running**. Stopped sandboxes, volumes and egress aren't charged. Model usage is billed by your LLM provider.
</details>

<details>
<summary>5. Why use <code>docker compose run</code> instead of <code>docker compose exec</code> in a cloud sandbox?</summary>

Because of a known limitation: `docker exec`-based commands (including `compose exec` and healthchecks) can reach the sandbox VM filesystem instead of the container's. A container's main command, as started by `run`, works correctly.
</details>

## Tell Docker what you think

Docker's team explicitly asks for feedback on what works, what doesn't, and where you'd take a different approach. If something in this lesson broke or surprised you, open an issue at [docker/sbx-releases](https://github.com/docker/sbx-releases/issues) (and in [this repo](https://github.com/ppiova/docker-ai-for-beginners/issues) so we can update the lesson).

## Resources

- [Introducing Cloud Sandboxes (Docker blog)](https://www.docker.com/blog/introducing-cloud-sandboxes-start-on-your-laptop-finish-in-the-cloud/)
- [Cloud sandboxes docs](https://docs.docker.com/ai/sandboxes/cloud/) · [Local vs cloud](https://docs.docker.com/ai/sandboxes/cloud/local-vs-cloud/) · [Move a sandbox](https://docs.docker.com/ai/sandboxes/cloud/move/)
- [Cloud network policy](https://docs.docker.com/ai/sandboxes/cloud/network-policy/) · [Cloud credentials](https://docs.docker.com/ai/sandboxes/cloud/credentials/)
- [Sign up & billing](https://docs.docker.com/agentic-platform/signup/)
- [$250 Cloud Sandboxes credit](https://www.docker.com/c/sbx-promo/)

## Next lesson

[07 · Your Model in Azure, Without Keys](../07-azure-foundry/) *(optional)*
