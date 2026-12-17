# 02 · Your First Sandbox

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 02 cover: Your First Sandbox. Look inside a microVM and control its network." width="100%">
</p>

> ~25 minutes · `sbx` CLI · Docker running (step 4) · No API key
>
> Run for real on Windows 11 with `sbx` 0.54.1 (November 30, 2026) again with 0.55.0 (December 2, 2026), and again with 0.57.0 (December 16, 2026), with the same results. The outputs below are from the second run, with the two lines that differ on 0.57.0 brought up to date, trimmed where you see `...` and with paths shortened. Not yet run on macOS or Linux: see [what has been tested](../docs/lab-validation.md).

> **Only have 5 minutes?** From the repository root, run `./02-first-sandbox/code/policy-lab.sh` (in PowerShell, `02-first-sandbox\code\policy-lab.ps1`). It does Lab 1 in one go, with no AI inside: the sandbox's own Docker, a blocked site, a rule that allows it, a deny that wins, what Balanced allows, and the network log. Then it removes the sandbox. It needs `sbx` and Docker running; if you have never used `sbx`, run `sbx policy init balanced` first.

## Introduction

In [lesson 01](../01-agents-act/) you saw what a plain container shares with your machine. **Docker Sandboxes** give each agent its own **microVM**, with its own kernel, filesystem, Docker daemon and network, and send every outbound connection through a policy proxy on your host.

You will start with the `shell` agent, a sandbox with no AI inside, to look at the boundary before trusting anything to it.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | The microVM boundary and the host proxy | `sbx exec policy-demo -- uname -r` gives a different kernel than lesson 01 |
| What can the agent see? | The workspace you mounted, not your home | `sbx exec policy-demo -- sh -c 'ls -la ~/.ssh'` (quoted, or your own shell expands `~`) |
| Where can it connect? | Only where your policy allows | `sbx policy log policy-demo` |
| **What does this not protect?** | The files of the workspace, and **your data on any destination the policy allows**: Balanced allows Gist and cloud storage. SSH agent forwarding, when your host runs an agent, lets it **sign** with your keys | `sbx policy check network --sandbox policy-demo gist.github.com` |

## Learning goals

- Describe the architecture: microVM, workspace mount, host-side proxy
- Create, inspect and remove a sandbox with the `sbx` CLI
- Control network access with **presets** and **allow/deny rules**

---

## Concepts

### 1. Why not just a container?

A container shares the host kernel, and to let an agent build images you'd have to mount the Docker socket, which effectively gives it root on your host. Sandboxes use a **hypervisor boundary** instead and give each agent a **private Docker daemon**.

| Approach | Isolation | Docker access | Good for |
|---|---|---|---|
| **Sandbox (microVM)** | Full (hypervisor) | Isolated daemon | Autonomous agents |
| Container + socket mount | Partial (namespaces) | **Shared host daemon** | Trusted tools |
| Docker-in-Docker | Partial (privileged) | Nested daemon | CI/CD pipelines |
| Running on the host | None | Host daemon | Manual development |

*Source: [Docker Sandboxes architecture](https://docs.docker.com/ai/sandboxes/architecture/)*

### 2. Architecture

```mermaid
flowchart LR
    subgraph HOST["Your machine (host)"]
        WS["Workspace<br/>~/docker-ai-for-beginners"]
        KC["OS keychain<br/>(real API keys)"]
        PX["Host proxy<br/>network policy + credential injection"]
        KC --- PX
    end

    subgraph VM["Sandbox (microVM)"]
        AG["Coding agent<br/>(autonomous)"]
        DD["Private Docker daemon"]
        CT["containers the agent builds & runs"]
        AG --> DD --> CT
    end

    WS <-. "shared folder<br/>(same absolute path)" .-> AG
    AG -- "all outbound TCP" --> PX
    PX -- "allowed requests only" --> NET["Internet<br/>model APIs, PyPI, GitHub..."]
```

Key ideas:

- **Only the workspace is shared.** It's mounted at the same absolute path (on Windows, check the path with `pwd` inside the sandbox), so error messages and paths match your host. Everything else (packages, images, containers) lives and dies with the sandbox.
- **Each sandbox has its own Docker daemon.** `docker compose up` inside the sandbox never shows up in your host's `docker ps`.
- **All outbound traffic goes through a proxy on your host**, which enforces the network policy.
- **Sandboxes persist** until you remove them. Stop one today, resume tomorrow with everything installed.

### 3. Network policy presets

The first time you run a sandbox, `sbx` asks you to pick a preset:

| Preset | CLI value | What it does |
|---|---|---|
| Open | `allow-all` | Everything is allowed |
| **Balanced** | `balanced` | Default deny, plus a baseline allowlist: AI provider APIs, package managers, code hosts, container registries, cloud services |
| Locked Down | `deny-all` | Nothing is allowed unless you (or the agent's kit) add a rule |

On top of the preset you add **allow** and **deny** rules, globally or per sandbox. **Deny always wins.** Under Balanced and Locked Down, a request that matches no rule is **blocked**, and `sbx` records an approval request. Approve it (`sbx policy approval ls`) and retry: approving affects later requests.

---

## Hands-on

### Lab 1 · Your first sandbox (no API key needed)

We start with the `shell` agent: a sandbox with a Bash shell and no AI agent. Perfect to see the isolation with your own eyes.

**1.** Initialize your network policy with the **Balanced** preset:

```bash
sbx policy init balanced
```

```text
Initialized global network policy balanced
```

If you had already chosen a preset, `sbx` answers `global network policy is already initialized; reset it first to change it` and changes nothing. Keep the one you have: the outputs below assume Balanced.

**2.** Create a sandbox named `policy-demo` for the sample app:

```bash
cd sample-app
sbx create --name policy-demo shell .
```

```text
info: "shell" now ships as a kit; resolving docker.io/sbx/shell:latest

SANDBOX
  Name:       policy-demo
  Agent:      shell
  ...
  Workspace:  C:\Users\<user>\...\sample-app → /c/Users/<user>/.../sample-app (rw)
  ...
  CPU:        8
  Memory:     16.0 GiB
...
  ✓ Created sandbox policy-demo
```

The arrow shows where your folder appears inside the sandbox. The lines left out are the kit and image digests and the image check.

> If it fails with `connection was forcibly closed` while resolving the kit, run it again: `sbx` contacts the registry every time.

**3.** Look at the boundary:

```bash
sbx exec policy-demo -- uname -r
sbx exec policy-demo -- sh -c 'pwd; echo $HOME; id -un; ls -la ~/.ssh'
```

```text
7.0.14-sailor.15-x86_64-4k
/c/Users/<user>/.../docker-ai-for-beginners/sample-app
/home/agent
agent
ls: cannot access '/home/agent/.ssh': No such file or directory
```

The kernel is **not** the one from lesson 01. On Windows the folder keeps its path, written the Linux way (`/c/Users/...`). Your SSH files are not there.

**4.** It has its own Docker daemon. Start a neighbor on your host, so that an empty list means something:

```bash
docker run -d --rm --name trust-demo-neighbor alpine:3.22 sleep 300
docker ps --filter name=trust-demo-neighbor --format '{{.Names}}'
sbx exec policy-demo -- docker ps
docker rm -f trust-demo-neighbor
```

```text
3e4b42101b74fa4cd37a3c36d48b42092981a5d21118f1765b9d266403d205e7
trust-demo-neighbor
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
trust-demo-neighbor
```

The second line is your host listing the neighbor. The third is the sandbox: only the header, no containers.

**5.** Now the network. No rule mentions `example.com`, so it is blocked and recorded:

```bash
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
sbx exec policy-demo -- curl -s https://example.com
```

```text
403
Approval required for example.com:443.

Review and respond with:
  sbx policy approval ls
```

> ⚠️ **Check the final status code, not the first line.** `curl -sI` prints `HTTP/1.1 200 OK` even for this blocked request, because that line comes from the proxy. An earlier version of this lesson made that mistake.
>
> The `sh -c "..."` matters too: without it, Git Bash on Windows rewrites `/dev/null` to `nul`, and the sandbox creates a file called `nul` in your folder.

**6.** Allow it **only for this sandbox**, and test again:

```bash
sbx policy allow network --sandbox policy-demo example.com
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
```

```text
Added rule 0c860f88-1dbf-4e31-b3a6-1c88cf0e3c84 to policy local (scope: sandbox:policy-demo): example.com [tcp]
200
```

Steps 3 to 6 in one picture:

<p align="center">
  <img src="../images/card-policy.svg" alt="Terminal session from lesson 02: the sandbox has its own kernel, a request to example.com is blocked, a rule allows it for that sandbox only, and the same request then returns 200." width="100%">
</p>

**7.** Block a destination, even one the preset allows. Deny wins:

```bash
sbx policy check network --sandbox policy-demo registry.npmjs.org
sbx policy deny network --sandbox policy-demo registry.npmjs.org
sbx policy check network --sandbox policy-demo registry.npmjs.org
```

```text
  Allowed:     registry.npmjs.org:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-package-managers
Added rule 132bdf2e-0865-43c0-a455-20195f0b326b to policy local (scope: sandbox:policy-demo): registry.npmjs.org [tcp,udp]
  Denied:      registry.npmjs.org:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Reason:      denied by local rule rule "local:132bdf2e-0865-43c0-a455-20195f0b326b"
```

The first check says `Allowed` (rule `default-package-managers`), the last one says `Denied`.

**8.** Go further with an **HTTP rule**: allow reading but block writing:

```bash
sbx policy deny network --sandbox policy-demo example.com --method POST
sbx exec policy-demo -- curl -s -X POST https://example.com
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
```

```text
Added rule aa25cef3-6138-474f-b6c4-d2dacc3574c9 to policy local (scope: sandbox:policy-demo): POST example.com/**
Blocked by local rule for example.com:443
200
```

**9.** Now the uncomfortable part. Ask what Balanced allows **without any rule of yours**:

```bash
sbx policy check network --sandbox policy-demo gist.github.com
sbx policy check network --sandbox policy-demo storage.googleapis.com
sbx policy check network --sandbox policy-demo pastebin.com
```

```text
  Allowed:     gist.github.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-code-and-containers
  Allowed:     storage.googleapis.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-cloud-infrastructure
  Denied:      pastebin.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Reason:      no matching allow rule (default deny)
```

In our run `gist.github.com` and `storage.googleapis.com` were **Allowed**, and so was `s3.amazonaws.com`. `pastebin.com` was denied. An agent that wants to leak your code does not need an exotic site: **an allowed destination where anyone can write is a way out.** If your task does not need them, deny them, or start from `deny-all`.

**10.** See everything the sandbox tried to reach:

```bash
sbx policy log policy-demo
```

```text
BLOCKED REQUESTS
SANDBOX       TYPE      HOST              PROXY     RULE                                                                                         REASON                                  LAST SEEN        COUNT
policy-demo   network   example.com:443   forward   HTTP request (query redacted)                                                                Denied by local rule                    00:07:26 2-Dec   4
policy-demo   network   example.com:443   forward   no applicable policies for op(action=net:connect:tcp, resource=net:domain:example.com:443)   No matching allow rule (default deny)   00:07:25 2-Dec   3

ALLOWED REQUESTS
SANDBOX       TYPE      HOST              PROXY            RULE          REASON   LAST SEEN        COUNT
policy-demo   network   example.com:443   forward          l7-required            00:07:27 2-Dec   4
policy-demo   network   example.com:443   forward-bypass                          00:07:25 2-Dec   4
```

You get two tables, blocked and allowed, with the rule and the reason for each one. The log is kept **by sandbox name** and survives `sbx rm`: if you reuse a name, you will see older entries too. That is why the counts above are higher than one run explains: we had used the name before.

**11.** Clean up. Since `sbx` 0.55, `sbx rm` refuses a sandbox that is still running, so stop it first; then it asks you to confirm. Removing a sandbox also removes the rules scoped to it:

```bash
sbx stop policy-demo
sbx rm policy-demo
```

```text
Stopped sandbox policy-demo
```

That is the output of `sbx stop`. `sbx rm` then asks you to confirm in the terminal; we did not capture that prompt.

> Want to run this lab in one go (for a demo or a video)? Use [`code/policy-lab.sh`](code/policy-lab.sh) (bash) or [`code/policy-lab.ps1`](code/policy-lab.ps1) (PowerShell).

---

## Challenge

**Close the way out.** In step 9, Balanced allowed destinations where anyone can write. Create the sandbox again and, using only rules scoped to it:

1. Deny `gist.github.com`, `storage.googleapis.com` and `s3.amazonaws.com`.
2. Prove each one with `sbx policy check network --sandbox policy-demo <host>`: all three must say `Denied`.
3. Find one more destination that Balanced allows and that your work in this repository does not need. `sbx policy ls policy-demo --wide` lists every rule that applies.

Then write the trust contract of your sandbox again. What changed in the third question?

## Knowledge check

<details>
<summary>1. You stored a rule allowing <code>example.com</code> and another denying it. What happens?</summary>

It's denied. **Deny rules always take precedence** over allow rules, including rules added by the preset or a kit.
</details>

<details>
<summary>2. <code>curl -sI</code> prints <code>HTTP/1.1 200 OK</code> for a host that no rule allows. Was the request allowed?</summary>

No. That first line comes from the proxy. Look at the final status code: a blocked request ends in `403`.
</details>

<details>
<summary>3. You removed <code>policy-demo</code> and created a new sandbox with the same name. Why does <code>sbx policy log</code> already show entries?</summary>

The log is kept by sandbox name and survives `sbx rm`. The rules scoped to the sandbox are removed with it; the log is not.
</details>

## Resources

- [Docker Sandboxes documentation](https://docs.docker.com/ai/sandboxes/)
- [Get started with local sandboxes](https://docs.docker.com/ai/sandboxes/get-started/)
- [Architecture](https://docs.docker.com/ai/sandboxes/architecture/) and [security model](https://docs.docker.com/ai/sandboxes/security/)
- [Why MicroVMs: The Architecture Behind Docker Sandboxes](https://www.docker.com/blog/why-microvms-the-architecture-behind-docker-sandboxes/) (Docker blog, April 16, 2026): the hypervisor each operating system uses
- [Local network policy](https://docs.docker.com/ai/governance/local/)
- [Manage credentials](https://docs.docker.com/ai/sandboxes/configuration/credentials/)
- [`sbx` CLI reference](https://docs.docker.com/reference/cli/sbx/)
- [Report issues & feedback](https://github.com/docker/sbx-releases/issues)

## Next lesson

[03 · An Agent at Work](../03-agent-at-work/)
