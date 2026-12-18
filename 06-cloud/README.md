# 06 · Cloud Sandboxes: Start on Your Laptop, Finish in the Cloud

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 06 cover: Cloud Sandboxes. Start on your laptop, finish in the cloud." width="100%">
</p>

> ~45 minutes · `sbx` CLI 0.54+ · Docker Agentic Platform (paid plan) · Any supported agent
>
> Run on December 17, 2026, Labs 0 to 4 and the clean-up, on Windows 11 with Git Bash, `sbx` 0.57.0 and Codex 0.177.4 with an API key, on the **sbx flex** plan. The agent ran non-interactively (`codex exec` through `sbx exec`), so attaching, detaching with `Ctrl+\` and the challenge have **not** been run: see [what has been tested](../docs/lab-validation.md).

> **Credit to start with.** In December 2026 the Console offered two plans: **sbx flex** (no monthly fee, pay for what you use, $50 of one-time compute credit) and **sbx +** ($20 a month, $250 of one-time compute credit, one cloud sandbox running 24/7 and $30 of inference credit a month). **Both need a credit card, and usage beyond the credit is charged.** New signups until **January 31, 2027** can also claim $250 of compute credit at **[docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/)**. Our whole run of the labs used about 2.6 hours of the default size, about $0.40 at list price.

> **Only have 5 minutes?** The labs need the paid account. Read [Local vs cloud at a glance](#1-local-vs-cloud-at-a-glance) and [Local or cloud?](#local-or-cloud) to decide whether you need it.

## Introduction

Local sandboxes (lessons [02](../02-first-sandbox/) to [05](../05-your-editor/)) are free and great. But sometimes your laptop isn't the right place for an agent:

- The task takes **hours**, and you want to close the lid and go home.
- You want to run **several agents in parallel** without melting your CPU.
- Your machine **can't do local virtualization** (a corporate VM, an older machine, a locked-down laptop).
- You want to **share a running preview** with a teammate through a URL.

**Cloud Sandboxes** run the same microVM sandboxes on **Docker-managed infrastructure**. Same `sbx` CLI, just add `--cloud`. And with `sbx move`, a sandbox can **travel** between your laptop and the cloud.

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
| Network policy | Local rules, plus your account policy | Your account policy, or **only** the sandbox's own rules when it has any (see Lab 1). Docker says **the account policy also applies to local sandboxes** |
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
| Installed packages, tools, Docker images inside the sandbox (in our cloud → local move, the Docker image did not come back) | Running processes, memory, open sockets |
| Credentials an agent wrote to files ⚠️ | Managed secrets, local network rules |

> ⚠️ Because host folders don't move, a sandbox you plan to move should keep its code **inside** the sandbox (a *mountless* sandbox with a cloned repo). That's what you'll build in Lab 3.

---

## Hands-on

### Lab 0 · Activate cloud access

**1.** If you qualify, claim the credit at [docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/). Then open the [Docker Agentic Platform Console](https://agentic-platform.docker.com/) with your **personal** Docker account and choose a plan under Usage & billing. We used **sbx flex**.

**2.** Make sure your `sbx` is recent enough (0.54+), sign in with the **same** account, and check access:

```bash
sbx version
sbx login
sbx --cloud diagnose
```

The last check, `Cloud entitlement`, must say `subscribed`. Without a plan it says `no Docker Agentic Platform subscription`. In our run the plan showed up in `sbx` at once, with no new `sbx login`.

**3.** Set a sensible default network policy for your cloud sandboxes (common dev services allowed, the rest blocked):

```bash
sbx --cloud policy init balanced
```

> ⚠️ **This changes more than the cloud.** Account-level `sbx --cloud policy` commands edit your Docker governance policy, and Docker's [documentation](https://docs.docker.com/ai/sandboxes/cloud/network-policy/) says that policy "also applies to local sandboxes". On 0.57.0 it took 2 seconds: the account policy went from allow-all to deny by default, with 196 allow rules (agent providers, GitHub, Docker Hub, PyPI, npm and more). On our machine `sbx policy ls` showed the same local rules before and after. Check yours.

### Lab 1 · Your first cloud sandbox

**1.** Store your agent's credential in the **cloud** secret store (local secrets don't carry over). Set `AGENT` as in lesson 03 and use the matching service name in these commands.

```bash
# OpenAI account sign-in (OAuth)...
sbx --cloud secret set openai --oauth
# ...or an API key
sbx --cloud secret set openai
```

**2.** Create a sandbox **without attaching**. Give it a 2-hour TTL that **stops** (not deletes) at expiration. The `balanced` policy of Lab 0 already allows GitHub, Docker Hub and PyPI, which the task needs:

```bash
sbx --cloud create --name helpdesk-cloud \
  --ttl 2h --on-timeout stop \
  "$AGENT"
```

It took 7 seconds in our run.

> ⚠️ **Don't add `--allow-network` here.** A cloud sandbox with network rules of its own gets **only** those, plus its agent's, and not the account policy. We tried `--allow-network github.com:443`: the clone worked, but `docker compose` got `Forbidden` from Docker Hub and the tests never ran. `sbx --cloud policy ls helpdesk-cloud` shows the rules one sandbox really has, and `sbx --cloud policy log helpdesk-cloud` what it blocked.

**3.** Cloud sandboxes can't see your disk, so clone the course repo **inside** it:

```bash
sbx --cloud exec helpdesk-cloud git clone \
  https://github.com/ppiova/docker-ai-for-beginners.git \
  /home/agent/workspace/docker-ai-for-beginners
```

> On Windows, run `export MSYS_NO_PATHCONV=1` in Git Bash first. Without it, Git Bash rewrites `/home/agent/...` and the repository lands in `C:/Program Files/Git/home/agent/workspace/...` inside the sandbox.

**4.** Attach to the agent and paste the task from [`code/AGENT_TASK.md`](code/AGENT_TASK.md) (a rate limiter for `/ask`, with tests run in Docker):

```bash
sbx --cloud attach helpdesk-cloud
```

**5.** Now the magic: press **`Ctrl+\`** to **detach**. The agent keeps working in the cloud. Close your laptop if you want.

In our run we did not attach: Codex got the task through `codex exec`, started with `sbx --cloud exec` in the repository folder. It took 44 seconds and about 15,000 tokens, added `app/rate_limit.py` and its test, and the tests gave `6 passed` with Docker inside the cloud sandbox.

**6.** Check on it later:

```bash
sbx --cloud ls
sbx --cloud ttl helpdesk-cloud         # how long until it expires?
sbx --cloud ttl +30m helpdesk-cloud    # need more time? extend it
sbx --cloud attach helpdesk-cloud      # jump back in
```

`sbx --cloud ttl` answers like this:

```text
Expires in 1h59m (MAX remaining: 23h59m).
```

**7.** When it's done, bring the result home as a patch and apply it on a clean branch (a patch made from `main` may not apply on top of the changes from lessons 03 and 05):

```bash
git switch -c lab-06 main
sbx --cloud cp helpdesk-cloud:/home/agent/workspace/changes.patch ./changes.patch
git apply --check changes.patch && git apply changes.patch
git diff --stat
git status --short
```

`git diff --stat` lists only the changed files; `git status --short` also shows the new ones. In our run the patch applied, and `docker compose run --rm --build tests` in `sample-app` gave `6 passed` on the host too.

> **Known limitation:** inside cloud sandboxes, `docker exec`, `docker compose exec` and **healthchecks** can hit the sandbox VM's filesystem instead of the container's. That's why the task uses `docker compose run` (the container's main command), which works correctly. See [Docker exec and healthchecks](https://docs.docker.com/ai/sandboxes/cloud/usage/#docker-exec-and-healthchecks).

### Lab 2 · Share a live preview with a public URL

**1.** Ask the agent (attached) to start the API:

> Run `cd sample-app && API_BIND=0.0.0.0 docker compose up -d --build api` and confirm it answers on port 8000.

**2.** Expose the sandbox port:

```bash
sbx --cloud port publish helpdesk-cloud 8000
```

The command prints a **public HTTPS URL**, like `https://8000-<sandbox-id>.sbx.sandboxes-cloud.docker.com`. Open `<url>/docs` and share it with a teammate. In our run `/`, `/docs` and `/ask` answered from the host in about 0.3 seconds with no sign-in, and the rate limiter of Lab 1 answered `429` after 30 requests.

**3.** Treat that URL as **public**: anyone with the link can reach it. Remove it when you're done:

```bash
sbx --cloud port unpublish helpdesk-cloud 8000
```

After it, the same URL answered `404`.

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

The CLI warns you about what doesn't transfer (local network rules, managed secrets). Read the warnings! In our run the move took 83 seconds, said it would apply the **kit's network rules** to the cloud sandbox, stopped the local sandbox without deleting it, and left a **template** in the cloud (`sbx --cloud template ls`). The clean-up removes both.

**4.** Find your sandbox in the cloud (the destination is named `moved-helpdesk-mobile` plus a short unique suffix) and continue:

```bash
sbx --cloud ls
sbx --cloud attach <cloud-sandbox-name>
```

The files are there: in our run the two changed files, and the agent's own settings in `~/.codex` (its `auth.json` held only the `proxy-managed` placeholder). Codex used the cloud secret of Lab 1. Only running processes restart.

> ⚠️ **The moved sandbox gets its kit's network rules, not your account policy.** In our run Docker Hub and PyPI were blocked, so the tests could not build. Allow them for that one sandbox, and give the change a few minutes (about 4 in our run). Then the tests gave `5 passed`.

```bash
sbx --cloud policy allow network --sandbox <cloud-sandbox-name> \
  "**.docker.io,**.docker.com,pypi.org,files.pythonhosted.org"
```

**5.** Back home? Move it back to your laptop:

```bash
sbx move <cloud-sandbox-name> --to local --name helpdesk-back
sbx run --name helpdesk-back
```

In a terminal, the move back asks you to confirm (`--force` skips the question). In our run it took 80 seconds and stopped the cloud sandbox without deleting it. The files were back and the tests passed, but the Docker image built in the cloud was not: `docker images` was empty until the tests built it again.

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

`env create` shows the plan and asks `Approve this plan? (y/N)`, because the file gives the sandbox your `openai` cloud secret. Then it **bakes** a template for the agent (about 20 seconds) and creates the sandbox. `env run` needs an interactive terminal, or `--detach`. In our run the sandbox from `env create` was deleted when its 2-hour TTL ran out, as asked; `env run` then created a new one with the default 1-hour TTL, `APP_ENV=cloud` and 2 vCPU. `env rm` removed the sandbox but not the baked template.

### Clean up (and stop paying)

```bash
sbx --cloud ls                         # what's still running?
sbx --cloud stop helpdesk-cloud        # pause: no compute charge while stopped
sbx --cloud rm helpdesk-cloud          # delete for good, once ls no longer says "stopping"
sbx --cloud rm <cloud-sandbox-name>
sbx stop helpdesk-mobile helpdesk-back   # sbx rm refuses a running local sandbox
sbx rm helpdesk-mobile helpdesk-back
sbx --cloud env rm ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud template ls                # sbx move and sbx --cloud env leave templates behind
sbx --cloud template rm <template-name>
sbx --cloud secret rm openai           # the credential stored in Lab 1
rm changes.patch && git switch main     # the patch and the branch of Lab 1
```

`sbx --cloud rm` works on a running sandbox. Right after `stop` it fails with `Deletion during a lifecycle transition is not supported` until the stop is over (about 30 seconds in our run). In a terminal, `rm` asks you to confirm.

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

<details>
<summary>6. You created a cloud sandbox with <code>--allow-network github.com:443</code>. Why can't <code>docker compose</code> pull images in it?</summary>

A cloud sandbox with rules of its own gets only those, plus its agent's, and not your account policy. Docker Hub is not in that list. Create it without the flag, or allow the hosts for that sandbox with `sbx --cloud policy allow network --sandbox`.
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
