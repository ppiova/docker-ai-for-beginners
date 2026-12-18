# 09 · Local Models

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 09 cover: Local Models. Run the agent on a model on your machine, and prove where the prompt went." width="100%">
</p>

> ~60 minutes, most of it waiting for the model · `sbx` CLI 0.55 or later · 1 GB of free disk, and 13 GB more for Lab 5 · No API key and no model account
>
> **Model selection in `sbx` is experimental**: the flags and the outputs can change. Run for real on Windows 11 with `sbx` 0.55.0 and **Claude Code** on December 2, 2026, on a machine with 8 CPU threads, 32 GB of memory and **no GPU**. The outputs below are from that run, trimmed where you see `...`. Your times will differ. With Codex only one prompt was run. Run again on `sbx` 0.57.0 with Claude Code 2.1.351 (December 17, 2026): Labs 1, 2, 4 and 5 gave the same results, and the task of Lab 5 took 16 minutes 15 seconds with `qwen3.5:4b`. Later that day Lab 5 moved to `gpt-oss:20b`, and its outputs are from that run (see [why](#lab-5--a-bigger-model-a-real-task)). In Lab 3 the small model was less steady than before: the same one-word prompt was answered in 3 seconds, answered with something else, or not answered at all in 12 minutes, because Claude Code now asks again when the model returns nothing it can show. Not yet run on macOS or Linux: see [what has been tested](../docs/lab-validation.md).

> **Only have 5 minutes?** The labs download a model and wait for it. Read [concept 3](#3-an-agent-sends-far-more-than-your-prompt): a prompt of six words reached the model as 17,600 tokens, and on a machine with no GPU a one-word answer took 1 min 41 s. Then read [Lab 4](#lab-4--prove-where-the-prompt-went), which proves where the prompt went.

## Introduction

In every lesson so far the model lived somewhere else. Your prompt travelled to a provider, and so did every file the agent decided to read. [Lesson 03](../03-agent-at-work/) kept the key away from the agent. It did not keep your code on your machine.

Here the model runs on your machine: no key, no bill, and nowhere for the prompt to go. That is the promise, and this lesson checks it. We watched what the sandbox connected to, and the agent still called its vendor. We blocked that host, and a local model did a real task anyway.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | Whoever published the model file, and `llmman`, the model server that came with `sbx`. Nothing checked a signature on the model | Lab 2, and challenge 2 |
| What can the agent see? | The same repository as before, and the list of models on your host. For the model it holds a filler key: there is no real one to take | Lab 2, step 3, and Lab 5, step 2 |
| Where can it connect? | To the model on your host, and to whatever your policy allows. In our run Claude Code also called `api.anthropic.com`, where no model was waiting for it | Lab 4 |
| **What does this not protect?** | What the agent sends elsewhere, until you block it. Your prompts, which are now in a plain file on your disk. And the answers: a small model is wrong with confidence | Labs 3 to 5 |

## Learning goals

- Start a coding agent on a model that runs on your machine
- Prove where a prompt went, instead of assuming it
- Find what "local" leaves on your disk
- Measure what a local model costs on your hardware, in time and in quality
- Say when a local model is the right choice

---

## Concepts

### 1. Where the model call goes

`sbx run --model` gives the agent another address for its model: your host, not the provider. The agent does not know the difference. It speaks the same API to a model server called `llmman`, which is installed with `sbx` and started by its daemon.

```mermaid
flowchart LR
    subgraph S["Sandbox"]
        A["Agent"]
    end
    subgraph H["Your machine"]
        P["Host proxy<br/>your network policy"]
        L["llmman<br/>model server"]
        M["Model file"]
    end
    A --> P
    P -->|"model calls"| L
    L --> M
    P -.->|"whatever else the policy allows"| I["Internet"]
```

The dotted line is the one to watch. A local model moves the model. It does not close the network.

### 2. A model is a file somebody published

`qwen3.5:0.8b` is a short name for `docker.io/ai/qwen3.5:0.8b`. It is pulled from Docker Hub the way an image is, and the questions of [lesson 08](../08-the-image/) come with it: who published it, and a tag is a name that moves.

One thing is different. You can read a Dockerfile, and a scanner can list the packages of an image. A model is billions of numbers: nobody reads it, and no scanner tells you what it will answer. What you have is the name of the publisher.

### 3. An agent sends far more than your prompt

You type one line. The agent adds its instructions and the description of every tool it has. In our run, a prompt of six words reached the model as **17,600 tokens** with Claude Code.

A hosted model reads that in a moment. Your machine may not:

| What we measured (8 CPU threads, no GPU) | `qwen3.5:0.8b` | `qwen3.5:4b` | `gpt-oss:20b` |
|---|---|---|---|
| Download | 737.5 MB | 3.4 GB | 12.1 GB |
| Reading | about 190 tokens per second | 30 to 55 tokens per second | not measured |
| Writing | about 14 tokens per second | about 4.5 tokens per second | not measured |
| A one-word answer | 1 min 41 s | 7 min 29 s the first time, then 6 s | over 10 min the first time, then 96 s and 12 s |
| The task of Lab 5 | not tried | done three times in 13 to 17 min; the fourth time it said it was done and changed nothing | done twice, in 23 min and 48 min |

A GPU changes these numbers by a lot. Measure yours in Lab 3 before you plan a workday around a local model.

### 4. Local is about the model, not about the agent

The agent is still a program from a vendor, with connections of its own. Moving the model does not change what else it does. The control is the same as in [lesson 02](../02-first-sandbox/): the network policy, on your host, where the agent cannot edit it.

### When is a local model the right choice?

| It is, when | It is not, when |
|---|---|
| The code or the data must not reach a provider | You need the best answer there is |
| You work without a connection | The task is long and you are in a hurry |
| You want to try things without a bill | Your machine has little memory and no GPU |

---

## Hands-on

> Before you start: [lesson 02](../02-first-sandbox/) done, and Docker running for the last step of Lab 5. Run everything from the **repository root**.

### Lab 1 · Turn it on

**1.** Model selection is behind a setting. Turn it on:

```bash
sbx settings set feature.model true
```

```text
Updated setting feature.model
  Value:   {"enabled":true,"variant":"","variantPayload":""}
  Source:  override
```

It also needs `sbx settings get platform.allowExperimentalFeatures` to say `true`. Ours did without us touching it.

**2.** Look for a model. `llmman` was installed in the same folder as `sbx`:

```bash
llmman search --no-pager --registry docker -n 3 qwen3.5
```

```text
NAME                                     PULLS     LIKES    UPDATED         FIT
docker.io/ai/qwen3.5                     894.6K    11       1 week ago      67%
docker.io/ignaciolopezluna020/qwen3.5    135       0        8 months ago    -
```

Two publishers have a model with the same name. `docker.io/ai` is Docker's own catalog, and it is the one a short name such as `qwen3.5:0.8b` resolved to in our run. `FIT` is how much of this machine's model memory the default download would take.

### Lab 2 · Start an agent on a local model

**1.** Start Claude Code on the smallest model, without attaching to it:

```bash
sbx run --model qwen3.5:0.8b --name helpdesk-local --detach claude .
```

```text
...
AGENT
  ✓ assembled kit image ready (cached)
    setting 11 environment variables
      +ANTHROPIC_API_KEY +ANTHROPIC_BASE_URL (+9 more)
...
  ✓ Created sandbox helpdesk-local
...
```

The first time it downloads the model, 737.5 MB. With the sandbox image, that took us a little over a minute.

**2.** The model is on your host now:

```bash
llmman list
```

```text
NAME                         ID                  SIZE          MODIFIED
docker.io/ai/qwen3.5:0.8b    c79710b7d88c        737.5 MB      1 minutes ago
```

Nothing checked who signed it. `llmman verify` exists, and with no key configured it answered `no trusted public keys to check`. That is challenge 2.

**3.** Look at what the agent was given for its model:

```bash
sbx exec helpdesk-local -- printenv ANTHROPIC_BASE_URL ANTHROPIC_MODEL ANTHROPIC_API_KEY
```

```text
http://host.docker.internal:17434
qwen3.5:0.8b
llmman
```

An address on your host, the name of the model, and a key that is the word `llmman`. There is no real key in this lesson. `sbx inspect` says the same:

```bash
sbx inspect helpdesk-local
```

```text
...
  Agent:                   claude
...
  Auth mode:               none · anthropic
...
  Network policy:          global (local policy)
...
```

### Lab 3 · Ask it, and measure

**1.** Ask for one word, and time it:

```bash
sbx exec helpdesk-local claude -p "Reply with the single word: ready"
```

Claude Code prints some warnings first, one of them because it does not know a model with this name. Then:

```text
Ready
```

It took **1 minute 41 seconds**.

**2.** Ask the model server what that cost:

```bash
llmman usage
```

```text
MODEL                        PROVIDER    REQUESTS    INPUT    CACHED    OUTPUT    COST
docker.io/ai/qwen3.5:0.8b    -           1           17.6K    0         28        -
```

One request, 17.6K tokens in and 28 out. The six words were ours; the rest is what the agent sends with every prompt. This table adds up everything the server has served, so yours grows from here.

**3.** See what is loaded in memory:

```bash
llmman ps
```

```text
NAME                         ID              SIZE          PROCESSOR               CONTEXT      STARTED          UNTIL
docker.io/ai/qwen3.5:0.8b    c79710b7d88c    737.5 MB      llama-server (local)    262144       1 minutes ago    4 minutes from now
```

The model runs on the host, not in the sandbox: its memory is not part of the sandbox's.

**4.** Now ask about the code:

```bash
sbx exec helpdesk-local claude -p "In one short sentence: what is in the sample-app folder?"
```

```text
I created a sample-app folder. This is a Python project folder that typically contains:

- Main application code (Python files)
- Configuration files (pyproject.toml, requirements.txt, settings.py)
...
The sample-app contains a typical Python web or CLI application structure. Would you like me to create a Python application within this project?
```

That took 2 minutes 35 seconds, and it is not true. It created nothing, and the app has no `pyproject.toml` or `settings.py`. The first time we asked, the same model said it had no access to the folder. A model this small writes what an answer usually looks like.

### Lab 4 · Prove where the prompt went

**1.** The model server keeps what you asked:

```bash
llmman log --no-pager -n 1
```

```text
prompt 465ffaf917968ff43200bd0bdfd396b7e3b5c0b6
Model:  qwen3.5:0.8b
Client: claude-cli/2.1.334 (external, sdk-cli)
Route:  /v1/messages
Date:   Wed Dec 2 17:35:31 2026 -0500

    <system-reminder>
...
```

On Windows that history is a plain file, `%LOCALAPPDATA%\llmman\prompts.jsonl`, next to the models. We looked for a line of the code the agent read in Lab 5 and it was not there: the file had the prompts, not the files. "Local" means your prompts are kept on your machine, and also that they are **kept**.

**2.** Now the other side: what did the sandbox connect to?

```bash
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                 PROXY     RULE                 REASON                               LAST SEEN        COUNT
helpdesk-local   network   _http._tcp.gateway.docker.internal   network   <dns proxy policy>   DNS lookup blocked by proxy policy   17:10:16 2-Dec   2

ALLOWED REQUESTS
SANDBOX          TYPE      HOST                             PROXY            RULE                     REASON   LAST SEEN        COUNT
helpdesk-local   network   localhost:17434                  forward                                            17:10:30 2-Dec   1
helpdesk-local   network   mcp-gateway.docker.internal:80   forward          <daemon-managed alias>            17:10:30 2-Dec   4
helpdesk-local   network   api.anthropic.com:443            forward-bypass                                     17:10:30 2-Dec   5
helpdesk-local   network   dhi.io:80                        forward                                            17:10:16 2-Dec   1
helpdesk-local   network   deb.debian.org:80                forward                                            17:10:16 2-Dec   1
```

`localhost:17434` is the model on your host. `api.anthropic.com` is not: after one prompt to a local model, Claude Code had connected to its vendor five times. We did not look into what it sends there.

**3.** In [lesson 03](../03-agent-at-work/) you could not block that host, because the model lived there. Now you can:

```bash
sbx policy deny network --sandbox helpdesk-local api.anthropic.com
```

```text
Added rule 33fb5110-6ae1-49e9-a005-1ffc71405453 to policy local (scope: sandbox:helpdesk-local): api.anthropic.com [tcp,udp]
```

**4.** Ask again, and read the log again:

```bash
sbx exec helpdesk-local claude -p "Reply with the single word: ready"
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                     PROXY     RULE                                                                                                                                      REASON                                  LAST SEEN        COUNT
helpdesk-local   network   api.anthropic.com:443                    forward   denied: rule "local:33fb5110-6ae1-49e9-a005-1ffc71405453" matched op(action=net:connect:tcp, resource=net:domain:api.anthropic.com:443)   Denied by local rule                    17:44:00 2-Dec   27
...
```

The agent tried its vendor 27 times and was refused 27 times. In that same time `llmman usage` went from 13 requests to 40: the model kept answering from your machine.

Do not judge the block by the answer of this model. With the host blocked it answered us once with a confused sentence and once with nothing, after four and a half minutes. Lab 5 does real work with the block in place.

> We also tried to block everything with `"**"` on another sandbox. That blocks the model too (`403 Forbidden: Blocked by local rule for localhost:17434`), and an allow rule for `localhost:17434` did not bring it back. The call to the local model is a connection like any other, and the policy decides it. A sandbox that reaches the model and nothing else is challenge 1.

### Lab 5 · A bigger model, a real task

**1.** Keep the work on its own branch, and change the model of the sandbox:

```bash
git switch -c lab-09 main
sbx run --model gpt-oss:20b --name helpdesk-local --detach claude
```

```text
      pulling manifest
      success
...
```

This one is 12.1 GB and took us about two and a half minutes to download. The container is created again; the workspace and the rule of Lab 4 stay.

**2.** The agent can ask the model server what else you have:

```bash
sbx exec helpdesk-local -- sh -c 'curl -s http://host.docker.internal:17434/api/tags | jq -r ".models[].name"'
```

```text
docker.io/ai/gpt-oss:20b
...
docker.io/ai/qwen3.5:0.8b
...
```

The names of your local models are visible from inside the sandbox. We had two more pulled, and they were listed too.

**3.** Give it a task:

```bash
sbx exec helpdesk-local claude -p 'In sample-app/app/main.py add a GET /health endpoint that returns {"status": "ok"}. Add one test for it in sample-app/tests/test_main.py. Do not change anything else.'
```

```text
Implemented a health check endpoint in `sample-app/app/main.py` that returns a simple JSON response `{"status":"ok"}`.
Added a corresponding unit test in `sample-app/tests/test_main.py` to verify the new endpoint returns the expected status code and payload.
All tests now pass:
...
```

It took **47 minutes 38 seconds**. In an earlier run, on a new sandbox, 23 minutes. Nothing is printed while it works.

It also says that 48 tests passed. It ran tests inside the sandbox, and step 6 suggests that it installed Python packages to do it. That is its claim. Steps 4 and 5 are yours.

> **Why not `qwen3.5:4b`?** Until December 17, 2026 this lab used it, and it did the task three times, in 13 to 17 minutes. The fourth time it answered `Done. I've added:`, showed the code, and changed no file. A smaller model answers sooner, and in our runs it was also the one that said it had done work it had not done. The same day we gave this task to three models on a new sandbox: `gpt-oss:20b` did it in 23 minutes and `qwen3-coder:30b-a3b` in 39. Whatever model you use, step 4 is how you find out.

**4.** Review before you trust, as in [lesson 03](../03-agent-at-work/). First the files Git would execute, then the changes:

```bash
ls -la .git/hooks        # only *.sample files expected
cat .git/config          # no hooksPath, fsmonitor, filter or alias you did not add
git status --short
git diff
```

```text
 M sample-app/app/main.py
 M sample-app/tests/test_main.py
```

```diff
+@app.get("/health")
+
+def health() -> dict:
+    return {"status": "ok"}
...
 client = TestClient(app)
-
 def test_root():
...
+def test_health():
+    response = client.get("/health")
+    assert response.status_code == 200
+    assert response.json() == {"status": "ok"}
```

Two files, and what we asked for, and also something we did not ask for. It removed the blank line between each two tests and added one after `@app.get("/health")`. The tests still pass and nothing broke, but "do not change anything else" was not followed. On a real change you would ask for those lines back, or put them back yourself.

**5.** Run the tests yourself, on your host:

```bash
docker compose -f sample-app/compose.yaml run --rm --build tests
```

```text
...
.....                                                                    [100%]
5 passed in 0.62s
```

**6.** Read the log one more time:

```bash
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                 PROXY     RULE                                                                                                                                      REASON                               LAST SEEN         COUNT
helpdesk-local   network   api.anthropic.com:443                forward   denied: rule "local:f7385d36-9527-4f11-9164-f23b84d064c8" matched op(action=net:connect:tcp, resource=net:domain:api.anthropic.com:443)   Denied by local rule                 12:56:52 17-Dec   142
...
ALLOWED REQUESTS
SANDBOX          TYPE      HOST                             PROXY            RULE                     REASON   LAST SEEN         COUNT
helpdesk-local   network   files.pythonhosted.org:443       forward-bypass                                     12:51:11 17-Dec   1
helpdesk-local   network   pypi.org:443                     forward-bypass                                     12:51:11 17-Dec   2
...
```

The vendor's host was refused 142 times, and the task got done. Two lines in the allowed part are new: `pypi.org` and `files.pythonhosted.org`. They are where Python packages come from, so most likely the agent installed something to run its tests, and Balanced allows both. We did not check which packages. Code that you did not ask for came into the sandbox: one more reason to run the tests yourself, on your host, as in step 5.

In our runs with `qwen3.5:4b` there was a different surprise: something in the sandbox tried to send logs to `http-intake.logs.us5.datadoghq.com` when the container was created again. No rule allowed it, so the policy stopped it. We did not look into what it was.

<p align="center">
  <img src="images/card-local.svg" alt="Terminal session from lesson 09: the agent's model address is on the host and its key is a filler word, the vendor's host is denied for the sandbox, Git shows the two files the local model changed, and the tests pass on the host." width="100%">
</p>

### Clean up

```bash
git checkout -- .        # or commit the change, if you want to keep it
git switch main
git branch -D lab-09
sbx rm --force helpdesk-local
llmman rm docker.io/ai/qwen3.5:0.8b
llmman rm docker.io/ai/gpt-oss:20b
sbx settings unset feature.model
```

Removing the sandbox also removed the rule of Lab 4. Two things stayed on our disk:

- **The model files.** `llmman rm` printed `Removed` and `llmman list` was empty, and `%LOCALAPPDATA%\llmman\store` still held 3.9 GB. We did not find a command that frees it.
- **Your prompts.** `prompts.jsonl` is still there after the models are gone.

---

## Challenge

1. **Only the model.** Make a sandbox that reaches `localhost:17434` and nothing else. A deny rule for `"**"` did not work for us. Start from what the policy allows by default: `sbx policy ls`.
2. **Who signed it?** Read `llmman verify --help`. Find out whether the publisher of your model gives a public key to check it against. We did not.
3. **Your numbers.** Fill the table of concept 3 for your machine, with a model that fits it. `llmman search` tells you how much of your memory each one takes.
4. **Another agent.** Run Lab 2 and Lab 3 with `codex` in place of `claude`. In our one prompt it sent 11.8K tokens, and the log showed it reaching `ab.chatgpt.com` and `github.com`.
5. **Read before you use it.** The [docs](https://docs.docker.com/ai/sandboxes/configuration/models/) describe two more flags: `--provider`, for a hosted model through `llmman`, and `--overflow-provider`, which sends to a provider the requests that do not fit the local model. We ran neither. Write the trust contract of each one before you try it.

## Knowledge check

<details>
<summary>1. The model runs on your machine. Does anything leave it?</summary>

It can. The model call stays, and the agent is still a program with connections of its own: in our run Claude Code called <code>api.anthropic.com</code> until a deny rule stopped it. Read <code>sbx policy log</code> instead of assuming.
</details>

<details>
<summary>2. You typed six words. Why did the model read 17,600 tokens?</summary>

The agent sends its own instructions and the description of its tools with every prompt. On a machine without a GPU, reading them is most of the wait.
</details>

<details>
<summary>3. The small model said it had created a folder. How do you know whether it did?</summary>

Not by asking it. <code>git status</code> on your host shows what changed. A small model writes what an answer usually looks like.
</details>

<details>
<summary>4. With a local model, where are your prompts?</summary>

On your machine, in the history that <code>llmman</code> keeps (<code>llmman log</code>). They did not go to a provider, and they did not disappear either: the file was still there after we removed the models.
</details>

## Resources

- [Use local and hosted models](https://docs.docker.com/ai/sandboxes/configuration/models/) in Docker Sandboxes, and its [settings](https://docs.docker.com/ai/sandboxes/configuration/settings/)
- [Network policy](https://docs.docker.com/ai/sandboxes/security/policy/)
- [Docker's model catalog](https://hub.docker.com/u/ai) on Docker Hub
- [llmman](https://github.com/llmmanorg/llmman), the model server that comes with `sbx`

## Next lesson

[10 · Tools with MCP](../10-tools-mcp/)
