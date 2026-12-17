# 03 · An Agent at Work

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 03 cover: An Agent at Work. Let an agent work with keys it can't read, and review before you trust." width="100%">
</p>

> ~30 minutes · `sbx` CLI · A coding-agent account
>
> Run on November 30, 2026 with **Claude Code** (Windows 11, `sbx` 0.54.1, Balanced), and on December 6, 2026 with **Codex** 0.174.0 (`sbx` 0.55.0): the task, the review and Lab 3. Codex 0.177.4 did all three again on `sbx` 0.57.0 (December 16, 2026), with the same results. OpenCode has **not** been run: see [what has been tested](../docs/lab-validation.md). No outputs are shown for steps nobody has run.

> **Only have 5 minutes?** Store your agent's credential ([Lab 1](#lab-1--give-your-agent-credentials-the-safe-way)), then do steps 1 and 2 of [Lab 2](#lab-2--let-an-agent-improve-the-helpdesk-assistant): create the sandbox and look for your key inside it. You will find a marker, `proxy-managed`, not your key. Give the agent its task when you have the full 30 minutes, or remove the sandbox as in [Clean up](#clean-up).

## Introduction

A coding agent is most useful when it works on its own: it installs packages, runs tests, fixes what broke and tries again. Approving every command defeats the purpose. Running without approvals is often called *YOLO mode*; this course calls it **autonomous mode**.

Here you let an agent improve the [HelpDesk Assistant](../sample-app/) autonomously, with credentials it can use but never read, and you review the result before anything on your machine trusts it.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | The host proxy with your keys | `sbx secret ls` (values are never printed) |
| What can the agent see? | The repository, placeholders instead of keys, and **who you are**: after a Claude sign-in, your name, email and organization | Lab 2, step 2 |
| Where can it connect? | Its model, what your policy allows, and, with a Claude subscription, **the connectors of your claude.ai account** unless you deny them | Lab 2, step 2, and `sbx policy log helpdesk` |
| **What does this not protect?** | Your repository, `.git/` and `sbxenv.yaml` included. Nor what the agent **does** with a credential, or with your code, on an allowed site. And a stored login is **global**: every new sandbox of that agent starts signed in | Lab 2, step 4, and `sbx secret ls` |

## Learning goals

- Choose an agent and store its credential so it never sees the key
- Let it work autonomously and watch it from your host
- **Review before you trust**: check `.git` before running Git
- Reach a service that runs inside the sandbox

---

## Concepts

### 1. Credential injection: the agent never sees your key

```mermaid
sequenceDiagram
    participant A as Agent (in sandbox)
    participant P as Host proxy
    participant K as OS keychain
    participant M as api.openai.com
    A->>P: POST /v1/responses<br/>Authorization: proxy-managed
    P->>P: Is api.openai.com allowed by policy?
    P->>K: Look up secret for service "openai"
    K-->>P: real API key
    P->>M: POST /v1/responses<br/>Authorization: Bearer sk-...
    M-->>A: response
```

Inside the sandbox the credential is just a **sentinel value**. If a prompt injection convinces the agent to print or exfiltrate its environment, there is no key to steal.

### 2. A hidden key is not a harmless key

The agent cannot read your credential, but it **can use it**. When we signed in with a Claude subscription, the sandbox also received the connectors of that claude.ai account: mail, calendar and files among them. A `Connected` connector lets an autonomous agent read or change things **outside** the sandbox, and it goes through the domains of the model provider, which Balanced allows.

Two things that we expected to limit this did not:

- A **new** sandbox, where nobody signed in, started with the same login and the same connectors.
- Deleting the approval file (`credentials.yaml`) did not change that.

What worked is a rule on the host, which the agent cannot remove: deny `mcp-proxy.anthropic.com`. Lab 2 starts with it.

---

## Hands-on

> Before you start: [lesson 02](../02-first-sandbox/) done. Run everything from the **repository root**.

### Lab 1 · Give your agent credentials, the safe way

Choose an agent. We ran the task with Claude Code and with Codex. With OpenCode it has not been run yet:

```bash
AGENT=claude     # or: codex, opencode
```

In PowerShell: `$AGENT = "claude"`. Keep the same terminal, or set it again.

| Agent | Credential |
|---|---|
| `codex` | `sbx secret set openai` (API key) or `sbx secret set openai --oauth` (account sign-in) |
| `claude` | `/login` inside the sandbox (subscription; read the note below), or `sbx secret set anthropic` (API key, not run by us) |
| `opencode` | The secret of the provider you use |

See [supported agents](https://docs.docker.com/ai/sandboxes/agents/) for each one. For example, for Codex:

```bash
# Option A: sign in with your OpenAI/ChatGPT account (OAuth runs on your host)
sbx secret set openai --oauth

# Option B: store an OpenAI API key (you'll be prompted for the value)
sbx secret set openai
```

> **Secrets are global by default**: every sandbox can use them. Add `--sandbox helpdesk` to an API key to limit it to this one. `--oauth` logins are always global.

<details>
<summary>Claude: <code>/login</code> ends with <i>HTTP 401</i></summary>

This happened to us. The sign-in is fine, but `sbx` withholds the token because it has no **binding**: an approval that says where that credential may go. The sign of it is this line when you create the sandbox:

```text
Note: no binding authorizes anthropic — the credential was not injected.
```

`sbx` can ask for the approval in a terminal, but neither `sbx run` nor `sbx create` asked us on 0.54.1. (On 0.57.0, `sbx create` with the `shell-credentials` kit did ask, for an API key: see the Aider notes in [lesson 05](../05-your-editor/).) [Docker's documentation](https://docs.docker.com/ai/sandboxes/configuration/credentials/) lets you write it yourself, in `%APPDATA%\sbx\credentials.yaml` on Windows or `~/.config/sbx/credentials.yaml` elsewhere:

```yaml
bindings:
  anthropic:
    oauth:
      domains: [platform.claude.com, api.anthropic.com]
```

It holds no secret. Read it as what it is: permission for your account to be used by your sandboxes. Create it, remove and create the sandbox again, and sign in. The documentation has no OAuth example; this is the one that worked for us on 0.54.1.
</details>

Optionally, let agents use GitHub (to open PRs) by reusing your `gh` login, resolved on demand on your host:

```bash
sbx secret set github --command 'gh auth token'
```

Check what's stored (values are never printed):

```bash
sbx secret ls
```

### Lab 2 · Let an agent improve the HelpDesk Assistant

**1.** Go back to the **repository root** (so the agent also sees the Git history) and create a named sandbox **with the rule already in place**:

```bash
git switch -c lab-03 main   # keep each lesson on its own branch
sbx create --name helpdesk --deny-network mcp-proxy.anthropic.com "$AGENT" .
sbx run --name helpdesk
```

The first run pulls the agent image. Next time it starts in seconds. With other agents the rule does no harm, but it doesn't cover them: look up what your account connects to.

**2.** Sign in if the agent asks, and **before giving it any task** check what came with the login. From a second terminal (these are for Claude):

The tokens are markers:

```bash
sbx exec helpdesk -- sh -c 'grep -o "sk-ant-[a-z0-9-]*" ~/.claude/.credentials.json'
```

```text
sk-ant-oat01-proxy-managed
sk-ant-ort01-proxy-managed
```

Your account connectors have no access. Only `mcp-gateway`, which is Docker's, may say `Connected`:

```bash
sbx exec helpdesk claude mcp list
```

```text
claude.ai <connector>: https://... - ! Needs authentication
mcp-gateway: http://mcp-gateway.docker.internal/mcp (HTTP) - ✔ Connected
```

And these are the **names** of the account fields the agent can read. After signing in inside the sandbox, ours included `emailAddress`, `fullName` and `organizationName`:

```bash
sbx exec helpdesk -- sh -c 'jq -r ".oauthAccount // {} | keys | join(\" \")" ~/.claude.json'
```

> What this does not cover: the rule blocks the path Claude Code uses for connectors. You cannot block `api.anthropic.com`, because the model lives there, and we did not test what else your login allows on it. [Lesson 07](../07-azure-foundry/) uses a model that lives elsewhere, so there you can.

**With Codex** the check is one command. The key is a marker:

```bash
sbx exec helpdesk -- printenv OPENAI_API_KEY
```

```text
proxy-managed
```

The same marker is in `~/.codex/auth.json`. In our runs (Codex 0.172.0 and 0.174.0 with an API key, `sbx` 0.55.0) the policy log showed Codex reaching `chatgpt.com` when it started, before its first call to `api.openai.com`, and also `github.com` and `ab.chatgpt.com`. We did not look into what it sends there. On `sbx` 0.57.0, Codex 0.177.4 reached the same four hosts.

Now give the agent the task in [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Copy and paste it into the agent. In short: add `/health` and `/faqs` endpoints, write tests, and **run the tests with Docker inside the sandbox**.

**3.** While it works, open a **second terminal** on your host:

```bash
sbx ls
```

**4.** Before running **any** Git command on your host, look for files that Git would execute. Read them directly, because even `git status` obeys `.git/config`:

```bash
ls -la .git/hooks        # only *.sample files expected
cat .git/config          # no hooksPath, fsmonitor, filter or alias you did not add
cat sbxenv.yaml          # no commands you did not add: lesson 04 runs this file
```

Then review the changes:

```bash
git status
git diff
```

**5.** The agent built images and ran containers... but not on your machine:

```bash
docker ps          # on your host: nothing from the agent
sbx exec helpdesk docker ps -a    # inside the sandbox: its containers, if it kept any
sbx exec helpdesk docker images   # and the images it built
```

> **This is the key insight of the lesson.** The agent had full autonomy (sudo, Docker, package installs), and the packages, images and containers stayed off your host. The files in your workspace did change, which is why you reviewed them in step 4.
>
> In our run Claude Code added both endpoints and four tests, 8 tests passed (we ran them again ourselves), only three files in `sample-app/` changed, and `docker build` did not need any extra certificate. Codex did the same in 42 seconds: both endpoints, four tests, two files changed, and 8 passed again when we ran them. It ran the tests with `docker compose run --rm`, so `docker ps -a` showed nothing and `docker images` showed the image. Your agent may do it differently.

<details>
<summary>Troubleshooting: <code>docker build</code> inside the sandbox fails with <i>self-signed certificate in certificate chain</i></summary>

Containers started by the sandbox's Docker Engine have **their own trust store** and don't inherit the sandbox proxy's CA. If `pip install` fails during a build inside the sandbox, the official fix is to add the proxy CA to the build image. Ask the agent to follow [Certificate errors during Docker builds](https://docs.docker.com/ai/sandboxes/troubleshooting/#certificate-errors-during-docker-builds), and keep the generated `sbx-proxy-ca.crt` **out of Git**. It's already in this repo's [`.gitignore`](../.gitignore).
</details>

### Lab 3 · Reach the app running inside the sandbox

This is where the lab ends:

<p align="center">
  <img src="images/card-port.svg" alt="Terminal session from lesson 03: the sandbox port is published, the host reaches the API on localhost 8080, the host's docker ps is empty, and docker ps inside the sandbox shows the API container." width="100%">
</p>

Sandboxes are network-isolated, so your browser can't reach the API yet. Ask the agent to start it:

> Start the API with `cd sample-app && API_BIND=0.0.0.0 docker compose up -d --build api` and confirm it answers on port 8000.

Then publish the sandbox port on your host:

```bash
sbx port publish helpdesk 8080:8000
```

If it doesn't answer at once, wait a few seconds: the API may still be starting.

Open <http://localhost:8080/docs>. That's the API running in the sandbox's private Docker daemon. When you're done:

```bash
sbx port unpublish helpdesk 8080:8000
```

Happy with the result? Save it on its branch and go back to `main`, so the next labs start clean:

```bash
git add sample-app && git commit -m "Lesson 03: health and faqs endpoints"
git switch main
```

### Clean up

```bash
sbx stop helpdesk   # pause: keeps everything installed
sbx rm helpdesk     # delete the sandbox and everything inside it
```

**Deleting the sandbox does not sign you out.** Look at what is left on your host:

```bash
sbx secret ls
```

A `(global)` row means that the next sandbox starts with your account. Remove it when you are done (for Claude, also delete the `credentials.yaml` file if you created it):

```bash
sbx secret rm anthropic
sbx secret rm openai      # if you stored it for Codex
```

---

## Challenge

**Lock it down.** Re-run Lab 2 on a new branch (`git switch -c lab-03-locked main`), but this time:

1. Create the sandbox with **deny** rules for PyPI, scoped to that sandbox only:

   ```bash
   sbx run --name helpdesk-locked --deny-network mcp-proxy.anthropic.com --deny-network pypi.org --deny-network files.pythonhosted.org "$AGENT"
   ```

2. Ask the agent to add a new dependency (for example, `rapidfuzz` for fuzzy search).
3. Observe what happens and find the blocked requests with `sbx policy log`.
4. Decide: what's the *minimum* set of rules that lets the agent finish the task? Remove the deny rules and replace them with the narrowest allow rules you can.

Share your final rule set in an [issue](https://github.com/ppiova/docker-ai-for-beginners/issues) or on social media with `#DockerSandboxes`.

## Knowledge check

<details>
<summary>1. Where does your OpenAI API key live when you run <code>sbx secret set openai</code>?</summary>

In your OS keychain on the **host**. The sandbox only sees a sentinel value; the host proxy swaps in the real key on requests to the provider's domains.
</details>

<details>
<summary>2. The agent ran <code>docker compose up</code>. Why don't you see the containers in your host's <code>docker ps</code>?</summary>

Each sandbox has its **own private Docker daemon** inside the microVM. Use `sbx exec <name> docker ps` to see them.
</details>

<details>
<summary>3. The agent only has a placeholder instead of your token. Is your account safe from it?</summary>

It can't steal the token, but it can act with it, because the proxy puts the real one in every allowed request. What limits it is where it can connect, what your account connects to, and what you review.
</details>

## Next lesson

[04 · Review Its Work](../04-review-its-work/)
