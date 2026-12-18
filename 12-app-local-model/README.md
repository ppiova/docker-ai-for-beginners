# 12 · Your App on a Local Model *(extra)*

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 12 cover: Your App on a Local Model. You will: give the sample app a model on your machine with Compose, and check who else can call it." width="100%">
</p>

> ~45 minutes · Docker Desktop with Docker Model Runner, Compose 2.38 or later · 5 GB of free disk, and 12 GB more for Lab 6 · No API key and no model account
>
> **An extra lesson, after the capstone.** Lessons 00 to 11 are about the agent. This one is about your app: the agent of [lesson 09](../09-local-models/) ran on a local model; here the HelpDesk app does. Run for real on Windows 11 with Docker Desktop 4.103.0, Docker Model Runner 1.2.11 and Compose 5.8.1, on December 17, 2026, on a machine with 8 CPU threads, 32 GB of memory and **no GPU**. The outputs below are from that run, trimmed where you see `...`. Your times will differ. Not yet run on macOS or Linux: see [what has been tested](../docs/lab-validation.md).

> **Only have 5 minutes?** Read [concept 2](#2-pick-the-model-for-the-job-not-the-biggest-one): the model that did the agent's task in lesson 09 took 14 to 18 seconds per answer here, and a model a third of its size took 2 to 4. Then read [Lab 5](#lab-5--any-container-can-call-the-model-and-it-keeps-the-prompts): any container on your machine can call the model, with no key.

## Introduction

In lesson 09 the agent ran on a model on your machine. The app it worked on still answered questions with keyword matching: one shared word is enough, so "What is your phone number?" got the answer about changing your email.

Here the app itself answers from a local model. Docker Model Runner serves the model, Compose wires it to the app, and nothing needs a key. We measure what that costs on a machine with no GPU, pick the model for the job, and check who else can reach it.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | Whoever published the two model files, and Docker Model Runner, which serves them. The models are pinned by digest, and nothing checked a signature | Lab 1, Lab 5 |
| What can the app see? | Two addresses and two model names, from Compose. No key: there is none. It can also list every model on your machine | Lab 3, Lab 5 |
| Where can it connect? | To the model server, and to the internet like any container. The models answer from your machine | Lab 3, Lab 5 |
| **What does this not protect?** | Every container on your machine can call the model, with no key, whether Compose gave it the address or not. The prompts are kept by the model server. And a tag in your model store is not the tag on Docker Hub | Lab 5 |

## Learning goals

- Pull a model and run it with Docker Model Runner
- Call it from your host and from a container, with the API your app already knows
- Wire a model to an app with Compose's `models:` element
- Decide when the model should not be asked at all
- Pick a model for the job, and measure it

---

## Concepts

### 1. Docker Model Runner serves the model, Compose hands it to your app

Docker Model Runner is part of Docker Desktop. It pulls models from Docker Hub like images, and serves them with llama.cpp, on your CPU or your GPU. It speaks the OpenAI API, so most app code needs only an address and a model name.

```mermaid
flowchart LR
    subgraph C["Compose project"]
        A["answers<br/>the HelpDesk service"]
    end
    subgraph H["Your machine"]
        R["Docker Model Runner<br/>llama.cpp"]
        E["embeddinggemma-2"]
        G["gemma4"]
    end
    O["Any other container"]
    A -->|"LLM_URL, EMBED_URL"| R
    R --> E
    R --> G
    O -.->|"no key needed"| R
```

`sbx` in lesson 09 came with its own model server, `llmman`. They do not share files: a model pulled by one is downloaded again by the other.

### 2. Pick the model for the job, not the biggest one

An agent sends the model its instructions and tools with every prompt: 17,600 tokens in lesson 09. It needs a model that follows them. This app sends one FAQ and one question: about 300 tokens. A small model is enough, and much faster.

| What we measured (8 CPU threads, no GPU) | `gemma4:e2b-qat` | `gpt-oss:20b` |
|---|---|---|
| Download | 3.61 GB, 57 s | 12.11 GB, 3 min 26 s |
| First answer, model loading | 20 s | 153 s |
| Next answers | 2 to 4 s | 14 to 18 s |
| Same answers? | yes | yes, in other words |

`gpt-oss:20b` is the model that did the agent's task in lesson 09. Here it gave the same answers, about five times slower.

### 3. Do not ask the model what it cannot know

The app first turns the question into numbers with an embedding model and finds the closest FAQ. If even the closest one is too far, the app says it does not know, and the chat model is never asked. That answer takes no time, and it cannot invent anything.

The line between "close enough" and "too far" is a number you measure, not one you guess. Lab 4 measures it.

### 4. Turn thinking off for short answers

Many new models write hidden reasoning before the answer. For a one-FAQ answer that is only waiting. The app turns it off, and Lab 2 shows the difference.

### When is a local model right for an app?

| It is, when | It is not, when |
|---|---|
| The questions or the data cannot reach a provider | You need the best answer that exists |
| A short answer from a short context is enough | Every answer must come in under a second on any laptop |
| You want no bill per question | The machine that runs the app has little memory |

---

## Hands-on

> Before you start: Docker Desktop running, with **Enable Docker Model Runner** on (Settings, AI tab), and **Enable host-side TCP support** on for Lab 2. Run everything from the **repository root**.

### Lab 1 · Pull a model and talk to it

**1.** Check that Model Runner is there:

```bash
docker model status
```

```text
Docker Model Runner is running

BACKEND    STATUS         DETAILS
llama.cpp  Running        llama.cpp v1.0.0-cpu (sha256:d2980708376c87d97b70fc145b08e4611df564ddb0259b1883648afe4bbb48e8) unknown
...
```

`cpu` is the build of llama.cpp: this machine has no GPU. On a fresh install the backend shows `Not Installed`, and Model Runner installs it on the first request.

**2.** Pull the chat model:

```bash
docker model pull ai/gemma4:e2b-qat
```

```text
...
Model pulled successfully
```

3.61 GB, in 57 seconds for us. `e2b` is the smallest size of Gemma 4, and `qat` means it was trained to be shrunk to 4 bits.

**3.** List what you have:

```bash
docker model ls
```

```text
MODEL NAME        PARAMETERS  QUANTIZATION  ARCHITECTURE  MODEL ID      CREATED       CONTEXT  SIZE
...
gemma4:e2b-qat                                            6cc1cac5af40  56 years ago
...
```

The empty columns and "56 years ago" are what version 1.2.11 printed for every model we pulled. Keep the `MODEL ID`: it is the start of the digest that Lab 3 pins.

**4.** Ask it one word:

```bash
docker model run ai/gemma4:e2b-qat "Reply with the single word: ready"
```

```text
Thinking:
Thinking Process:

1.  **Analyze the Request:** The user instructed me to reply with the single word: "ready".
...
--

ready
```

31 seconds, most of them loading the model. Before the word, the model wrote a plan for it. Lab 2 turns that off.

### Lab 2 · Call the model like the OpenAI API, and turn thinking off

**1.** Model Runner answers on `localhost:12434` with the OpenAI API:

```bash
curl -s http://localhost:12434/engines/v1/models
```

```text
{"object":"list","data":[...,{"id":"docker.io/ai/gemma4:e2b-qat","object":"model","created":0,"owned_by":"docker","dmr":{}}]}
```

The list has every model you pulled. On our machine the port listened on `127.0.0.1` only.

**2.** Ask the same word through the API:

```bash
curl -s http://localhost:12434/engines/v1/chat/completions -H 'Content-Type: application/json' -d '{"model": "ai/gemma4:e2b-qat", "messages": [{"role": "user", "content": "Reply with the single word: ready"}]}'
```

```text
{"choices":[{"finish_reason":"stop","index":0,"message":{"role":"assistant","content":"ready","reasoning_content":"Thinking Process:\n\n1.  **Analyze the Request:** ...
```

`reasoning_content` is the plan, sent next to the answer. Run it a few times: in our runs, two of four wrote no plan (2 tokens) and two wrote one (86 and 89 tokens).

**3.** Now with thinking off:

```bash
curl -s http://localhost:12434/engines/v1/chat/completions -H 'Content-Type: application/json' -d '{"model": "ai/gemma4:e2b-qat", "messages": [{"role": "user", "content": "Reply with the single word: ready"}], "chat_template_kwargs": {"enable_thinking": false}}'
```

```text
{"choices":[{"finish_reason":"stop","index":0,"message":{"role":"assistant","content":"ready"}}],...,"usage":{"completion_tokens":2,"prompt_tokens":16,"total_tokens":18,...
```

Two tokens, every time we tried. In our first tries, on the FAQ questions of Lab 3, this took an answer from 13 to 16 seconds down to 3 to 8; the finished service answered in 2 to 4 ([concept 2](#2-pick-the-model-for-the-job-not-the-biggest-one)). `chat_template_kwargs` is passed to the model's template; `gpt-oss:20b` ignored it in our runs.

### Lab 3 · Give the HelpDesk app a model with `models:`

The service is in [`code/`](code/): [`server.py`](code/server.py) (standard library only), its [`Dockerfile`](code/Dockerfile) and [`compose.yaml`](code/compose.yaml). The FAQs are the sample app's.

**1.** Read the end of `compose.yaml`:

```yaml
models:
  chat:
    model: ai/gemma4@sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241
  embed:
    model: ai/embeddinggemma-2@sha256:8154244a79535558564d4621eb028a2a0088000eb020a98c48151a245ddde481
```

Two models, pinned by digest as the base image was in [lesson 08](../08-the-image/). The service asks for both under `models:`, and says in which variables it wants their addresses.

**2.** Start it:

```bash
docker compose -f 12-app-local-model/code/compose.yaml up -d --build --wait
```

```text
...
 Container helpdesk-answers-answers-1 Healthy
```

Compose pulls the models if they are missing, before it starts the container. `--wait` returns when the port answers.

**3.** See what the service got:

```bash
docker compose -f 12-app-local-model/code/compose.yaml exec answers printenv LLM_URL LLM_MODEL EMBED_URL EMBED_MODEL
```

```text
http://model-runner.docker.internal/v1/
ai/gemma4@sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241
http://model-runner.docker.internal/v1/
ai/embeddinggemma-2@sha256:8154244a79535558564d4621eb028a2a0088000eb020a98c48151a245ddde481
```

An address and a model name, twice. No key.

**4.** Ask it the question that keyword matching got wrong, and two more:

```bash
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=What%20is%20your%20phone%20number"
curl -s "http://127.0.0.1:8080/ask?q=C%C3%B3mo%20cambio%20mi%20contrase%C3%B1a"
```

```text
{"question": "I forgot my password", "score": 0.82, "answer": "Go to Settings > Security and click 'Reset password'. You will receive an email with a link that is valid for 30 minutes.", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
{"question": "What is your phone number", "score": 0.68, "answer": "Sorry, I don't know that one yet. A human will follow up.", "source": null, "model": null}
{"question": "Cómo cambio mi contraseña", "score": 0.78, "answer": "Para cambiar tu contraseña, ve a Configuración > Seguridad y haz clic en 'Restablecer contraseña'. ...", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
```

The first took 20 seconds, loading both models; the same question again took 2. The phone number got "I don't know" in under a second, with no model asked (`"model": null`). The question in Spanish was answered in Spanish, from an English FAQ.

### Lab 4 · Choose when the app says "I don't know"

**1.** `score` is how close the closest FAQ was. Ask two questions the FAQ answers, in other words, and two it does not:

```bash
curl -s "http://127.0.0.1:8080/ask?q=can%20I%20get%20a%20refund"
curl -s "http://127.0.0.1:8080/ask?q=how%20do%20I%20download%20everything%20you%20have%20about%20me"
curl -s "http://127.0.0.1:8080/ask?q=Can%20I%20delete%20my%20account"
curl -s "http://127.0.0.1:8080/ask?q=Is%20there%20a%20dark%20mode"
```

```text
{"question": "can I get a refund", "score": 0.79, ..., "source": "refund-policy", ...}
{"question": "how do I download everything you have about me", "score": 0.77, ..., "source": "export-data", ...}
{"question": "Can I delete my account", "score": 0.72, "answer": "Sorry, I don't know that one yet. ...", "source": null, "model": null}
{"question": "Is there a dark mode", "score": 0.7, "answer": "Sorry, I don't know that one yet. ...", "source": null, "model": null}
```

The service's line is `0.76`. We chose it from sixteen questions: the ten the FAQ answers scored 0.77 to 0.88, the six it does not scored 0.67 to 0.75. The gap is small. Other FAQs, or another embedding model, need their own measure.

**2.** Lower the line, and ask again:

```bash
THRESHOLD=0.70 docker compose -f 12-app-local-model/code/compose.yaml up -d --wait
curl -s "http://127.0.0.1:8080/ask?q=Can%20I%20delete%20my%20account"
```

```text
{"question": "Can I delete my account", "score": 0.72, "answer": "I do not know.", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
```

The model got the FAQ about passwords, and said it did not know. Good. But the response still says `"source": "reset-password"`: a program that trusts that field would link the user to the wrong page. The line kept that from happening, and saved a model call.

**3.** Put the line back:

```bash
docker compose -f 12-app-local-model/code/compose.yaml up -d --wait
```

### Lab 5 · Any container can call the model, and it keeps the prompts

**1.** The model server keeps what it was asked:

```bash
docker model requests --model ai/gemma4:e2b-qat
```

```text
[{"count":6,"model":"sha256:6cc1cac5af40...","config":{},"records":[{...,"url":"/engines/v1/chat/completions","request":"{\"chat_template_kwargs\":{\"enable_thinking\":false},\"messages\":[{\"content\":\"You are a helpdesk assistant. ...
```

Every prompt and every answer, with the FAQ that went with it. On our machine the list was empty the next morning, after a day of requests. We did not find where it is kept, or a setting for it.

**2.** Now a container that Compose gave nothing:

```bash
docker run --rm curlimages/curl:8.17.0 -s http://model-runner.docker.internal/engines/v1/models
```

```text
{"object":"list","data":[{"id":"docker.io/ai/granite4.2:3b",...},{"id":"docker.io/ai/embeddinggemma-2:latest",...},{"id":"docker.io/ai/gpt-oss:20b",...},{"id":"docker.io/ai/gemma4:e2b-qat",...}]}
```

It lists every model, and it can call any of them. `models:` in Compose hands out an address; it does not decide who may use it. Any image you run, from any lesson, can use your models and your CPU, with no key.

> We also tried a Compose network with `internal: true`, to give the service the model and no internet. It lost the model too: the address did not answer. That is challenge 1.

**3.** Last, look at the tags in your store:

```bash
docker model inspect ai/gemma4:e2b-qat
```

```text
{
    "id": "sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241",
    "tags": [
        "docker.io/ai/gemma4:e2b-qat",
        "docker.io/ai/gemma4:latest"
    ],
...
```

Before Lab 3 this model had one tag. Pulling it by digest added `gemma4:latest`. On Docker Hub, `ai/gemma4:latest` was another model that day (digest `sha256:0223c5ed...`, 7.3 GB). On your machine, `ai/gemma4:latest` now means the small one. The digest in `compose.yaml` is what you can trust, as in lesson 08.

### Lab 6 · A bigger model: five times slower, no better answers

**1.** [`compose.bigger.yaml`](code/compose.bigger.yaml) swaps the chat model for `gpt-oss:20b`, the model of lesson 09's agent. Start the service with it:

```bash
docker compose -f 12-app-local-model/code/compose.yaml -f 12-app-local-model/code/compose.bigger.yaml up -d --wait
```

Compose downloads 12.11 GB first, even if you pulled `gpt-oss:20b` with `llmman` in lesson 09 (the two do not share files): 3 minutes 26 seconds for us.

**2.** Ask the same questions:

```bash
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=can%20I%20get%20a%20refund"
```

```text
{"question": "I forgot my password", "score": 0.82, "answer": "Go to Settings > Security and click “Reset password.” You’ll receive an email with a link that is valid for 30 minutes.", "source": "reset-password", "model": "ai/gpt-oss@sha256:008c..."}
...
{"question": "can I get a refund", "score": 0.79, "answer": "You can request a full refund within 14 days of purchase from Billing > Invoices > Request refund.", "source": "refund-policy", "model": "ai/gpt-oss@sha256:008c..."}
```

153 seconds for the first, then 14 and 18. The same facts as `gemma4`, in nicer typography. For this job the bigger model bought nothing.

**3.** See what is in memory now:

```bash
docker model ps
```

```text
MODEL NAME                                                                                BACKEND    MODE        UNTIL
gemma4@sha256:6cc1cac5af40...                                                             llama.cpp  completion  About a minute from now
embeddinggemma-2@sha256:8154244a7953...                                                   llama.cpp  completion  About a minute from now
embeddinggemma-2@sha256:8154244a7953...                                                   llama.cpp  embedding   4 minutes from now
gpt-oss@sha256:008cd4c511a1...                                                            llama.cpp  completion  4 minutes from now
```

Models stay loaded for a few minutes after their last request. The embedding model was loaded twice, once in a mode it never served. We did not find why.

### Clean-up

```bash
docker compose -f 12-app-local-model/code/compose.yaml down
docker model unload --all
docker model rm ai/gpt-oss:latest
```

A model pulled by digest gets the `latest` tag (Lab 5), so that is the name to remove. If you also pulled `ai/gpt-oss:20b` yourself, remove that tag too. `docker model ls` should not list `gpt-oss` any more.

Keep `gemma4` and `embeddinggemma-2` if you will do the challenges. `docker model df` is not a good guide to what is left: it said 38.50 GB while the model folder held 18 GB.

---

## Challenge

1. **The model and nothing else.** Give the service the model and no internet. An `internal: true` network cut both for us. Start from how the address `model-runner.docker.internal` is reached.
2. **An honest `source`.** In Lab 4, step 2, the answer said "I do not know" and `source` still named an FAQ. Change [`server.py`](code/server.py) so it cannot, and add a test to [`test_server.py`](code/test_server.py) that fails before your change.
3. **Your line.** Add five FAQs to a copy of `faqs.json`, and five questions for each. Measure the scores as in Lab 4, and choose your own `THRESHOLD`.
4. **Another small model.** Run Lab 3 with `ai/granite4.2:3b`. In our measure it gave nearly the same answers, and wrote at about half the speed of `gemma4`.

## Knowledge check

<details>
<summary>1. Compose gave the service a model with no key. Who else can use that model?</summary>

Any container on your machine, through <code>model-runner.docker.internal</code>, and any program on your machine through <code>localhost:12434</code> if host-side TCP is on. <code>models:</code> hands out an address; it is not access control.
</details>

<details>
<summary>2. Why does the app check a number before it asks the chat model?</summary>

So it does not ask a model what the FAQ cannot answer. Below the line the answer is "I don't know", at once, with no model call and no <code>source</code> to mislead anyone.
</details>

<details>
<summary>3. Lesson 09 needed a 20b model. Why is a small one enough here?</summary>

The agent sent 17,600 tokens of instructions and tools, and had to follow them. The app sends one FAQ and one question. Pick the model for the job, and measure it.
</details>

<details>
<summary>4. Your store says <code>ai/gemma4:latest</code>. Is that what Docker Hub calls latest?</summary>

Not necessarily. Pulling by digest tagged the small model as <code>latest</code> on our machine, while Docker Hub's <code>latest</code> was another model. Trust the digest.
</details>

## Resources

- [Docker Model Runner](https://docs.docker.com/ai/model-runner/), and its [API](https://docs.docker.com/ai/model-runner/api-reference/)
- [Define AI models in Compose](https://docs.docker.com/ai/compose/models-and-compose/), and the [`models` reference](https://docs.docker.com/reference/compose-file/models/)
- [Docker's model catalog](https://hub.docker.com/u/ai) on Docker Hub
- [Gemma 4](https://hub.docker.com/r/ai/gemma4), [EmbeddingGemma 2](https://hub.docker.com/r/ai/embeddinggemma-2) and [gpt-oss](https://hub.docker.com/r/ai/gpt-oss) on Docker Hub

## Back to the course

[Course map](../README.md#lessons)
