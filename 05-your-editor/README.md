# 05 · Sandboxes with Your Editor: Zed, VS Code + Cline, and Aider

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 05 cover: Sandboxes with Your Editor. Use Zed, VS Code + Cline or Aider with a sandbox." width="100%">
</p>

> ~40 minutes · *Experimental* · `sbx` CLI + your editor · Zed Agent, Cline, Aider

> **Only have 5 minutes?** Do steps 2 to 4 of [Lab 0](#lab-0--prepare-a-sandbox-you-can-ssh-into): `sbx setup ssh`, a `shell` sandbox, and `ssh helpdesk-ide.sbx`. Every editor in this lesson connects that way. Step 1 is for Cline: when you get there, do it and create the sandbox again.

## Introduction

In [lesson 03](../03-agent-at-work/) you ran agents in a terminal. But many developers live in their editor, or have a favorite agent that isn't on the built-in list. Good news: **you don't have to choose between your tools and a sandbox.**

There are two patterns, and this lesson teaches both:

1. **Editor outside, execution inside.** Your editor's UI stays on your machine and connects to the sandbox over SSH. Files, terminals, language servers and extensions run **in the sandbox**. You'll do this with **Zed** and with **VS Code + Cline**.
2. **Agent inside.** The whole agent runs in the sandbox. You'll do this with **Aider** (using an official community kit) and with the **Cline CLI**.

Docker users keep asking how to combine Sandboxes with Zed, Cline and Aider. This lesson answers all three.

> ⚠️ **Experimental lesson: treat the labs as field notes.** Partly run on December 1, 2026 (Windows 11, `sbx` 0.54.1): SSH; Zed 1.30.2 remote with the port forward; VS Code Remote-SSH with the Cline extension; the Cline CLI and the Aider kit. That day no agent finished the task: our Azure model rejected the requests of Cline and Aider (see Labs 2 and 3). On December 16, 2026 (`sbx` 0.57.0, OpenAI's `gpt-6-luna`) two agents did, each once and not interactively: the Cline CLI did the whole task, the tests with Docker included, and Aider did the code part (it said it could not run commands, so we ran the tests). Still not run: Zed's Agent Panel, the Cline extension with a model, and an interactive session. See [what has been tested](../docs/lab-validation.md).

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | The sandbox for what the agent **executes**, and your editor for the rest | The table "Where does each piece run?" below |
| What can the agent see? | The repository, and your Git name and email (`sbx` copies them into the sandbox). With Zed, the agent itself runs on your host. With VS Code, extensions in the sandbox can use your editor's accounts: GitHub Copilot called its API from there with ours | `sbx exec helpdesk-ide -- printenv OPENAI_API_KEY` shows a placeholder; `sbx policy log helpdesk-ide` shows who called what |
| Where can it connect? | Where the sandbox policy allows. Balanced blocked the telemetry of Cline and VS Code, the cloud metadata addresses, Debian's mirror and the extension downloads | `sbx policy log helpdesk-ide` |
| **What does this not protect?** | Your editor, its extensions and their keys on the host. Files in the workspace, such as `.vscode/tasks.json` and `.git/` | Review them as in lesson 03, step 4 |

## Learning goals

By the end of this lesson you will be able to:

- Enable SSH access to sandboxes and connect to `<name>.sbx`
- Open a sandbox from **Zed** with remote development
- Run **Cline** in VS Code over Remote-SSH, or as a CLI inside the sandbox
- Run **Aider** in a sandbox with the official kit
- Explain **where your API key lives** in each setup, and use **custom secrets** for tools that need one

---

## Concepts

### 1. How SSH to a sandbox works

`sbx setup ssh` adds a managed block to your `~/.ssh/config` for the `*.sbx` hosts. There's **no SSH server, no open port and no SSH key** involved. The connection is relayed by the `sbx` daemon over a local socket and is tied to your Docker login.

```mermaid
flowchart LR
    subgraph HOST["Your machine"]
        ED["Editor UI<br/>Zed / VS Code"]
        SSH["ssh helpdesk-ide.sbx"]
        D["sbx daemon<br/>(checks your Docker login)"]
        ED --> SSH -- "ProxyCommand<br/>local socket" --> D
    end
    subgraph VM["Sandbox helpdesk-ide"]
        SRV["Editor server<br/>files · terminals · LSP · extensions"]
        DOCK["private Docker daemon"]
        SRV --> DOCK
    end
    D --> SRV
```

Every sandbox is reachable as **`<sandbox-name>.sbx`**. If it's stopped, connecting starts it.

### 2. Where does each piece run?

This is the most important table of the lesson. It tells you what the sandbox protects in each setup.

| Setup | Editor UI | Code, terminal, tests | Calls to the LLM | Where the API key lives |
|---|---|---|---|---|
| **Zed** remote + Agent Panel | Host | **Sandbox** | **Host** (Zed client) | In Zed on your host |
| **VS Code** Remote-SSH + **Cline** extension | Host | **Sandbox** | **Sandbox** (Cline runs in the remote extension host) | Placeholder in the sandbox, real key on the host proxy (custom secret) |
| **Cline CLI** in a shell sandbox | None (terminal only) | **Sandbox** | **Sandbox** | Placeholder in the sandbox, real key on the host proxy (custom secret) |
| **Aider** kit | None (terminal only) | **Sandbox** | **Sandbox** | Host keychain via `sbx secret set` (kit-managed) |

Two takeaways:

- In **all** setups, the commands an agent runs (installs, scripts, `docker build`) happen in the sandbox, under its network policy. That's the main risk the sandbox removes.
- When the agent runs **inside** the sandbox, give it the API key through the **host proxy**, never by pasting the real key into the sandbox.

### 3. Custom secrets: the trick for tools without a built-in integration

Built-in agents and kits know how to receive credentials from the proxy. For any other tool, use a **custom secret** *(experimental)*:

```bash
printf '%s' "$OPENAI_API_KEY" | sbx secret set-custom --host api.openai.com --env OPENAI_API_KEY --value-stdin
```

Inside sandboxes, `OPENAI_API_KEY` is set to a **placeholder** like `sbx-cs-…`. When any process sends that placeholder in an HTTP header to `api.openai.com`, the host proxy replaces it with the real key. Your tool is happy because a key "exists". A prompt injection that dumps the environment only gets a useless placeholder.

The proxy replaces the placeholder only in the headers the secret covers: by default `Authorization`, `X-Api-Key` and a few more, or the ones you name with `--header`. On `sbx` 0.57.0, with a made-up secret, a request that carried the placeholder in another header got a `403` from the proxy, with the command that adds that header. And an endpoint that echoes its headers showed us the placeholder, not the value.

> ⚠️ Pipe the value in with `--value-stdin` as shown. `sbx` itself marks `--value` as less secure: the key ends up in your shell history when typed inline, and in the process arguments even when it comes from a variable.

---

## Hands-on

> Prerequisites: [lesson 03](../03-agent-at-work/) done, and an OpenAI API key exported in your host shell as `OPENAI_API_KEY` (or adapt the provider).

### Lab 0 · Prepare a sandbox you can SSH into

**1.** Store your key as a custom secret **before** creating the sandbox (Cline will use it):

```bash
printf '%s' "$OPENAI_API_KEY" | sbx secret set-custom --host api.openai.com --env OPENAI_API_KEY --value-stdin
```

The command prints the generated **placeholder**. New sandboxes get it as `OPENAI_API_KEY`. (Sandboxes that already exist don't. Recreate them or pass it with `sbx run -e`.)

**2.** Enable SSH access (once per machine, and again after upgrading `sbx` to 0.54):

```bash
sbx setup ssh
```

It writes a block between `# >>> Docker Sandboxes (managed: default) >>>` and its closing line, in `~/.ssh/config` (on Windows, `%USERPROFILE%\.ssh\config`, created if missing). `sbx setup ssh remove` takes it out.

**3.** From the **repository root**, start a clean branch and create a `shell` sandbox for the repo:

```bash
git switch -c lab-05 main
sbx create --name helpdesk-ide shell .
```

**4.** Test the connection:

```bash
ssh helpdesk-ide.sbx
pwd        # the same absolute path as the repo on your host
exit
```

> ⚠️ The sandbox mounts your repository with write access, `.git/` included. Check `.git/hooks` and `.git/config` before running Git on your host ([lesson 03, step 4](../03-agent-at-work/#lab-2--let-an-agent-improve-the-helpdesk-assistant)).

### Lab 1 · Zed

**1.** Open Zed once before you edit its settings: a `settings.json` we wrote before Zed's first launch was gone afterwards. Then tell Zed how to reach the sandbox. Open your Zed settings (`zed: open settings`) and add this connection (also in [`code/zed-settings.json`](code/zed-settings.json)):

```jsonc
{
  "ssh_connections": [
    {
      "host": "helpdesk-ide.sbx",
      "nickname": "helpdesk sandbox",
      // Download Zed's server on your laptop and upload it over SSH,
      // so the sandbox doesn't need network access to zed.dev
      "upload_binary_over_ssh": true,
      // Forward the API from the sandbox to http://localhost:8000
      "port_forwards": [{ "local_port": 8000, "remote_port": 8000 }]
    }
  ]
}
```

**2.** Open the repository **inside the sandbox**. The workspace is mounted at the same absolute path as on your host, so from the repository root run:

```bash
zed "ssh://helpdesk-ide.sbx$(pwd)"
```

Or use **Remote Projects** (`projects: open remote`), pick *helpdesk sandbox*, and choose the repo folder.

**3.** Open Zed's **terminal**. It's a shell in the sandbox. Try:

```bash
echo $HOME          # /home/agent
docker ps           # the sandbox's private daemon
cd sample-app && docker compose up -d --build api
```

Thanks to `port_forwards`, <http://localhost:8000/docs> on your host now shows the API running in the sandbox. Unlike `sbx port publish` in lesson 03, this works with the API's default `127.0.0.1`: the tunnel ends at the sandbox's own localhost. In our run Zed uploaded its server (about 110 MB) and the sandbox never contacted zed.dev. (If the build fails with a certificate error, see the [troubleshooting note in lesson 03](../03-agent-at-work/#lab-2--let-an-agent-improve-the-helpdesk-assistant).)

![Zed connected to the sandbox: the title bar reads helpdesk sandbox, the editor shows sample-app/app/main.py with a remote Python, and the terminal prints /home/agent, the user agent, the sandbox kernel, an empty docker ps and the prompt agent@helpdesk-ide](images/zed-remote.png)

*Zed 1.31 on Windows 11, `sbx` 0.55.0, December 2, 2026. Look at the top left: `helpdesk sandbox` is the connection from your settings. The terminal prompt, `agent@helpdesk-ide`, is a shell in the sandbox. We could not type in Zed, so the terminal was started with those five commands; the values are real.*

**4.** Open the **Agent Panel** and give it the task in [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Watch the agent's terminal commands and edits run **in the sandbox**. (We did not run this step. Zed's server in the sandbox tried to reach `cdn.agentclientprotocol.com`, its agent registry, and Balanced blocked it.)

> **Another way, from Docker's blog.** [How to use Claude Code in Zed with Docker Sandboxes](https://www.docker.com/blog/docker-sandboxes-claude-code-in-zed/) (December 7, 2026) does not use SSH. Claude Code runs in the sandbox, with the `claude-acp` kit, and Zed talks to it through an `agent_servers` entry in its settings. The post was written on macOS with `sbx` 0.51.0. On Windows with `sbx` 0.57.0 we ran the sandbox side only: the kit installs, and the agent answers Zed's protocol through `sbx exec -i`. We did not sign in or open Zed's panel.

> **Know what's protected.** The Zed agent itself (and its connection to the model) runs on your host. The sandbox protects your machine from everything the agent **executes**: shell commands, installs, builds and test runs.

<details>
<summary>Troubleshooting Zed</summary>

- **`Unsupported GPU` when Zed starts?** It happens on virtual machines and remote desktops, where Windows renders in software. Zed's own message gives the way out: start it with the environment variable `ZED_ALLOW_EMULATED_GPU=1`. It worked for us, and it was slow, as the message warns.
- **Check plain SSH first:** if `ssh helpdesk-ide.sbx` fails, Zed will too. Re-run `sbx setup ssh`.
- **Authentication or user errors:** Zed shells out to your `ssh` and reads `~/.ssh/config`, where `sbx` sets the user for `*.sbx` hosts. Don't set a `username` for this connection in Zed's settings.
- **Logs:** run `zed: open log` from the command palette. If you find a bug in the Zed ↔ Sandboxes combo, report it to [docker/sbx-releases](https://github.com/docker/sbx-releases/issues) and [zed-industries/zed](https://github.com/zed-industries/zed/issues).
- **`failed to upload file via STFP/SCP … No such file or directory`?** `sbx` starts SSH and SFTP sessions in the workspace, not in your home, and Zed uploads its server to a relative path (`.zed_server/…`). It happened to us in one of two sandboxes. Copy the server that Zed already downloaded on your host, using absolute paths, then connect again. Take the name from the error, without the `-download-…` part, and use your Zed version. On Windows, in Git Bash:

```bash
N=zed-remote-server-stable-1.30.2+stable.398.610ea4b8de1c6e887f03563f067278002f41256e   # the name from your error
ssh helpdesk-ide.sbx "mkdir -p ~/.zed_server"
scp "$LOCALAPPDATA/Zed/remote_servers/stable/linux-x86_64/1.30.2.gz" "helpdesk-ide.sbx:/home/agent/.zed_server/$N.gz"
ssh helpdesk-ide.sbx "cd ~/.zed_server && gunzip -f $N.gz && chmod +x $N"
```
</details>

### Lab 2 · VS Code + Cline

**1.** Install the **Remote - SSH** extension (`ms-vscode-remote.remote-ssh`) in VS Code.

**2.** Command Palette → **Remote-SSH: Connect to Host…** → type `helpdesk-ide.sbx` manually (pickers don't list `*.sbx` hosts). The first connection installs the VS Code server in the sandbox.

**3.** **File → Open Folder…** and enter the repo's absolute path (the same as on your host). The remote picker may start at `/home/agent`.

![VS Code connected to the sandbox: the status bar reads SSH: helpdesk-ide.sbx, the Explorer shows the course repository, and the terminal prints /home/agent, the user agent, the sandbox kernel and an empty docker ps](images/vscode-remote.png)

*VS Code 1.125 with Remote - SSH 0.124, `sbx` 0.55.0, December 2, 2026. Look at the bottom left: `SSH: helpdesk-ide.sbx`. The terminal is a shell in the sandbox: its home is `/home/agent`, its kernel is not yours, and its Docker has no containers. The window title bar is cropped.*

**4.** In the Extensions view, search **Cline** and click **Install in SSH: helpdesk-ide.sbx**. The extension runs **inside the sandbox**.

> In our run this failed. Balanced blocks the hosts the extension comes from (`<publisher>.gallery.vsassets.io` and `<publisher>.gallerycdn.vsassets.io`), and with them allowed, the download from the sandbox still dropped the TLS connection. What worked was downloading the extension on the host and installing that file in the sandbox. VS Code has a setting for that, `"remote.downloadExtensionsLocally": true`, which we did not test.

**5.** Get the **placeholder** for your key. It was printed in Lab 0, or read it from a host terminal:

```bash
sbx exec helpdesk-ide printenv OPENAI_API_KEY
```

You'll see something like `sbx-cs-…`. **That's not your key**, and that's the point.

**6.** In Cline's settings, choose the **OpenAI** provider, paste the placeholder as the API key, and pick a model. Cline's requests leave the sandbox with the placeholder; the host proxy swaps in the real key for `api.openai.com` only.

**7.** Give Cline the task in [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Because it runs in the sandbox, you can let it auto-approve commands with much less worry.

<details>
<summary>Troubleshooting VS Code</summary>

- **Stuck installing the VS Code server or the extension?** The download happens from inside the sandbox. Run `sbx policy log helpdesk-ide` on your host to see blocked hosts and allow them with `sbx policy allow network --sandbox helpdesk-ide <host>`. Or set `"remote.SSH.localServerDownload": "always"` so VS Code downloads the server on your host and uploads it.
- **Reconnect loop on macOS?** Set `"remote.SSH.useLocalServer": false` in your VS Code user settings.
- **`Host key verification failed`?** Remove every `Docker Sandboxes (managed…)` block from `~/.ssh/config`, from its `>>>` line to its `<<<` line, and run `sbx setup ssh` again.
</details>

#### Prefer the terminal? Cline CLI inside the sandbox

The `shell` sandbox has no Node.js, and Balanced blocks Debian's package mirror. On your host, allow the mirror for this sandbox only, then open a shell:

```bash
sbx policy allow network --sandbox helpdesk-ide deb.debian.org
sbx exec -it helpdesk-ide bash
```

Then, inside the sandbox:

```bash
sudo apt-get update && sudo apt-get install -y nodejs npm
sudo npm install -g cline
cline auth --provider openai-native --apikey "$OPENAI_API_KEY" --modelid gpt-6-luna   # stores the placeholder, not your key
cline --yolo "$(cat 05-your-editor/code/AGENT_TASK.md)"
```

We got Node 20 and Cline 3.0.77. npm may warn that it skipped Cline's install scripts, and Cline prints `hostname: not found`; neither stopped it. (Node's official build did not start: the image has no `libatomic`.)

On December 16, 2026 (`sbx` 0.57.0) Cline finished the whole task with `gpt-6-luna` in 57 seconds: it changed the two files, built the image and ran the tests with Docker inside the sandbox, and left the changes uncommitted in the workspace. The 5 tests also passed on our host. Two things were not as written. The key came from the `shell-credentials` kit (`OPENAI_API_KEY` was `proxy-managed`), not from the custom secret of section 3. And we ran Cline through `sbx exec`, with no terminal: there, Cline 3.0.77 refuses a folder it does not trust, until you set `CLINE_TRUST_WORKSPACE=1`.

`--yolo` auto-approves the agent's tools. Cline's own help describes it as *"DANGEROUS: use only in sandboxed environments"*. That's exactly where you are.

> **Using Azure OpenAI instead?** Point Cline at your resource with `--baseurl https://<resource>.openai.azure.com/openai/v1` and give it a token through a custom secret, as in [lesson 07](../07-azure-foundry/). The credential part worked for us: both requests reached Azure with a valid token, and the token never entered the sandbox. But Cline could not use our `gpt-6-luna` deployment. With `openai-native`, Azure asked for an image-generation header; with `openai`, it refused tools together with `reasoning_effort`. Try another deployment.

### Lab 3 · Aider with the official kit

Aider isn't a built-in agent, but Docker publishes a community **kit** for it in [docker/sbx-kits-contrib](https://github.com/docker/sbx-kits-contrib/tree/main/aider): a pre-built image with Aider installed and credential injection already wired for OpenAI, Gemini and other providers.

**1.** Store your OpenAI key as a regular service secret (the kit maps it to `api.openai.com`). A stored key is not enough: you also approve, once and in a terminal, that sandboxes may use it. With no key stored, the kit's sandbox warned `no binding authorizes anthropic, gemini, openai`. On `sbx` 0.57.0, with a key stored and already approved for another sandbox, the kit's sandbox got the key with no question, and the warning named only `anthropic, gemini`. If Aider gets a 401, see the binding note in [lesson 03](../03-agent-at-work/).

```bash
sbx secret set openai
```

**2.** From the **repository root**, start Aider in a new sandbox. The kit defaults to another provider's model, so pick an OpenAI model with Aider's own `--model` flag after `--`. We use `gpt-6-luna`, the cheapest on OpenAI's price list in December 2026. Aider 0.86.2 does not know it, so the second flag loads [two lines of settings](code/aider.model.settings.yml) for it (the note below says why):

```bash
sbx run --name helpdesk-aider docker.io/sbx/aider-kit:latest -- --model openai/gpt-6-luna --model-settings-file 05-your-editor/code/aider.model.settings.yml
```

In a terminal, `sbx` first asked us to approve the kit's credentials for the providers we had not stored, `anthropic` and `gemini`. The default answer, `3`, is to start without them.

> The kit is a *sandbox kit* (a full agent), so its reference goes where the agent name goes. `--kit` is only for *mixins* that add tools to a built-in agent. (The kit's own README still shows an older `--kit … aider` form.)

**3.** Inside Aider, add the files it should edit and paste the task:

```text
/add sample-app/app/main.py sample-app/tests/test_main.py
```

Then paste the content of [`code/AGENT_TASK.md`](code/AGENT_TASK.md).

**4.** Aider **auto-commits** each change. Because the workspace is the repo root, those commits land in your repository. Review them on your host:

```bash
git log --oneline -5
git show HEAD
```

Those commits carry **your** name and email: `sbx` copies your global Git identity into the sandbox. (On a host with no global identity, our commit was signed `Your Name`.) And Aider changes the workspace even before it calls the model: in our run it added `.aider*` to `.gitignore` and wrote `.aider.*` files, the chat history among them.

> **Using Azure OpenAI with the kit?** The kit's own `OPENAI_API_KEY` (a `proxy-managed` marker) hides a custom secret with the same name, so use `AIDER_OPENAI_API_KEY` and `AIDER_OPENAI_API_BASE`. Our request reached Azure with a valid token, but `gpt-6-luna` rejected the `temperature` 0 that Aider sends to models it does not know. The note below has a fix that worked with OpenAI; we have not tried it with Azure.

> **Why the settings file?** Aider 0.86.2 sends `temperature` 0 to models it does not know, and `gpt-6-luna` refuses it: `'temperature' does not support 0 with this model. Only the default (1) value is supported.` The file says `use_temperature: false` for that model, under the same name you give to `--model`. The fix comes from Docker's post below. For another model, change the name in both places.
>
> We ran this on `sbx` 0.57.0 (December 16, 2026). Without the file: the error, and no change. With it, and the whole task: Aider changed the two files and committed them in 25 seconds for US$ 0.0015. It did not do item 4: Aider answered that it could not run commands, and the kit's sandbox has no Docker engine. We ran that command on our host, and the 5 tests passed. It was one run, not interactive (`--message-file`, through `sbx exec`).

> **Another way, from Docker's blog.** [How to Use Docker Sandboxes with Aider](https://www.docker.com/blog/docker-sandboxes-aider/) (December 8, 2026) does not use this kit. It installs Aider in a `shell` sandbox with the `shell-credentials` kit, in clone mode, with an Anthropic model. The `temperature` fix of the note above comes from it. The post was written on macOS with `sbx` 0.51.0. On Windows with `sbx` 0.57.0 we ran it twice with OpenAI models, `gpt-4.1-mini` and then `gpt-6-luna` with the fix: created from a terminal so we could approve only the `openai` credential, Aider added an endpoint and a test and committed them in the sandbox, and nothing reached our repository until `git fetch`. Created without a terminal before that approval, the sandbox got no credential, as the post warns. After it, a new sandbox got the key with no question.

> Want the commits isolated until you review them? Use clone mode: add `--clone` to the `sbx run` command and fetch with `git fetch sandbox-helpdesk-aider` (see [lesson 04 · Lab 1](../04-review-its-work/#lab-1--two-agents-one-repo-clone-mode)).

### Clean up

```bash
sbx stop helpdesk-ide helpdesk-aider   # sbx rm refuses a running sandbox
sbx rm helpdesk-ide helpdesk-aider
sbx secret rm        # lists your secrets: pick the custom one by number (if you no longer need it)
```

To remove the SSH setup: `sbx setup ssh remove`.

---

## Which setup should I pick?

| If you... | Use |
|---|---|
| Love Zed and want its agent, but need safe execution | **Zed remote** (Lab 1) |
| Live in VS Code and use Cline | **Remote-SSH + Cline** (Lab 2) |
| Want fully autonomous runs, including model calls, in the sandbox | **Cline CLI** or **Aider kit** (Labs 2–3) |
| Want a reproducible setup for the whole team | Any of the above + an [`sbxenv.yaml`](../sbxenv.yaml) (lesson 04 · Lab 2) |

## Challenge

**Same task, two tools.** Run [`code/AGENT_TASK.md`](code/AGENT_TASK.md) with two different setups from this lesson, each in its **own** sandbox. Compare:

1. Time to green tests
2. Quality of the diff (would you merge it?)
3. Network activity: `sbx policy log <sandbox>`. Which one reached more hosts? Any surprises?

Bonus: create a third sandbox with `--deny-network` for a host you saw in the log and observe how each tool reacts.

## Knowledge check

<details>
<summary>1. What do you need to configure to SSH into a sandbox, and which port does it use?</summary>

Just run `sbx setup ssh` once. No port and no SSH key are involved: the `sbx` daemon relays the connection over a local socket and requires an active Docker login.
</details>

<details>
<summary>2. With Zed remote development, where does the Agent Panel talk to the model from?</summary>

From your **host**: the Zed client handles LLM calls. The sandbox runs the files, terminals, language servers and every command the agent executes.
</details>

<details>
<summary>3. Why paste the <code>sbx-cs-…</code> placeholder into Cline instead of your real key?</summary>

Because Cline runs inside the sandbox. With the placeholder, the real key never enters the sandbox: the host proxy replaces it only on requests to `api.openai.com`.
</details>

<details>
<summary>4. Aider auto-committed three changes you don't like. What's the safest way to avoid that next time?</summary>

Start the Aider sandbox in **clone mode** (`--clone`): the commits stay in the sandbox's private clone until you `git fetch sandbox-<name>` and decide.
</details>

## Resources

- [Editor and app integrations (SSH)](https://docs.docker.com/ai/sandboxes/integrations/) and [VS Code](https://docs.docker.com/ai/sandboxes/integrations/vscode/)
- [Custom secrets](https://docs.docker.com/ai/sandboxes/configuration/credentials/#custom-secrets)
- [Zed remote development](https://zed.dev/docs/remote-development)
- [How to use Claude Code in Zed with Docker Sandboxes](https://www.docker.com/blog/docker-sandboxes-claude-code-in-zed/) (Docker blog, December 7, 2026)
- [Cline CLI](https://github.com/cline/cline/tree/main/apps/cli)
- [Aider kit](https://github.com/docker/sbx-kits-contrib/tree/main/aider) · [Aider docs](https://aider.chat/docs/)
- [How to Use Docker Sandboxes with Aider](https://www.docker.com/blog/docker-sandboxes-aider/) (Docker blog, December 8, 2026)
- [Community kits (sbx-kits-contrib)](https://github.com/docker/sbx-kits-contrib)

## Next lesson

[06 · Cloud Sandboxes](../06-cloud/): start on your laptop, finish in the cloud.
