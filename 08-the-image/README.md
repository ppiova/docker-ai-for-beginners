# 08 · The Image

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 08 cover: The Image. Measure three images of the same app, and read a vulnerability scan as a list instead of a score." width="100%">
</p>

> ~40 minutes · Docker Desktop, or Docker Engine with the Scout CLI · A free Docker account, signed in (`docker login`) · No `sbx`, no API key
>
> Run for real on Windows 11 with Docker Desktop 4.78 (Engine 29.5.3, Scout CLI 1.21.0) on December 2, 2026. The outputs below are from that run, trimmed where you see `...`. **Scan results change every day**: your numbers will differ, and the way to read them will not. We ran the labs again on December 17, 2026 (Engine 29.10.2, Scout CLI 1.28.0): the same answers, and other numbers, which are in Lab 4. Not yet run on macOS or Linux: see [what has been tested](../docs/lab-validation.md).

> **Only have 5 minutes?** Do steps 1 and 2 of [Lab 2](#lab-2--stages-and-a-user): build the image this course ships and ask it who it runs as and what it carries. Then compare with the first draft's answer in [Lab 1](#lab-1--measure-the-first-draft), step 3: `root`. This part needs only Docker.

## Introduction

In [lesson 03](../03-agent-at-work/) an agent built the HelpDesk image inside its sandbox. The sandbox goes away when you remove it. **The image stays**: it is what you push, and what other people run.

An agent asked for a Dockerfile writes one that runs. So does a person in a hurry. This lesson measures three images of the same app: a first draft, the one this course ships, and one on a hardened base. One of the results surprised us, and we left it in.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | Whoever publishes the base image, every package on top of it, and the database your scanner reads | Lab 4 |
| What can the agent see? | Everything inside the image it runs in. In the first draft that is the tests, the Compose file, a shell and a package manager | Labs 1 to 3 |
| Where can it connect? | Anywhere. No image limits the network: whoever runs it does | Lab 5, step 2 |
| **What does this not protect?** | Vulnerabilities that have no fix yet, bugs in your own code, and whatever the scanner does not know. The hardened image still had findings | Lab 4 |

Here "the agent" is any code that gets to run in the container: your app, an agent, or somebody who broke into either.

## Learning goals

- Measure an image: its size, its user and what is inside
- Keep tests and build tools out with stages, and run as a non-root user
- Build on a hardened base image, and say what it removes and what it does not
- Read a scan as a list to work through, not as a score
- Start a container with less than the default

---

## Concepts

### 1. An image is everything you copied

`COPY . .` copies the folder: the tests, the Compose file, the Dockerfile itself. `pip install -r requirements-dev.txt` adds the test tools. None of it is needed to answer a request, and all of it is there for whoever gets in.

**Stages** fix this. Each `FROM` starts a new stage, and only the last one becomes the image. The [Dockerfile of the sample app](../sample-app/Dockerfile) has three:

```mermaid
flowchart LR
    B["base<br/>Python and the app's libraries"] --> T["test<br/>adds pytest and the tests<br/>never shipped"]
    B --> R["runtime<br/>adds the app and a non-root user<br/>this is the image"]
```

### 2. Root is the default

If the Dockerfile has no `USER` line, the app runs as `root` inside the container. [Lesson 01](../01-agents-act/) showed what a container shares with your machine. A root process is the worst one to have there when something else fails.

### 3. Most of your image is not yours

The app is a few files. Everything else comes from the line that says `FROM`:

| Base | What it is | Packages in our image |
|---|---|---|
| `python:3.15` | A full Debian with compilers and tools | 665 |
| `python:3.15-slim` | The same, with far less installed | 167 |
| `dhi.io/python:3.15` | A [Docker Hardened Image](https://docs.docker.com/dhi/): no shell, no `apt`, non-root by default | 112 |

A tag such as `3.15-slim` is a name that moves: tomorrow it can point to a different image. A **digest** (`@sha256:...`) names one exact image. Lab 5 reads it.

### 4. A scan is a list, not a score

A scanner reads the list of packages in the image and looks each one up in a database of known vulnerabilities. That gives you three things to remember:

- It only knows what is in its database today.
- Two publishers can rate the same flaw differently, so **counts from different bases do not compare**.
- A finding with a fix is work for you. A finding with no fix is a risk to know about. They are not the same line in your plan.

---

## Hands-on

> Run everything from the **repository root**. Sign in first with `docker login`: Scout asks for it, and we did not try `dhi.io` without it.

### Lab 1 · Measure the first draft

**1.** Read [`code/Dockerfile.first-draft`](code/Dockerfile.first-draft). It is short, and it works:

```dockerfile
FROM python:3.15
WORKDIR /app
COPY . .
RUN pip install -r requirements-dev.txt
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**2.** Build it:

```bash
docker build -f 08-the-image/code/Dockerfile.first-draft -t helpdesk:first-draft sample-app
```

**3.** Ask it who it runs as:

```bash
docker run --rm helpdesk:first-draft id
```

```text
uid=0(root) gid=0(root) groups=0(root)
```

**4.** Look at what it carries:

```bash
docker run --rm helpdesk:first-draft ls
docker run --rm helpdesk:first-draft pytest --version
```

```text
Dockerfile
README.md
app
compose.yaml
data
pytest.ini
requirements-dev.txt
requirements.txt
tests
pytest 9.2.0
```

The app needs `app` and `data`. The rest came along with `COPY . .`.

### Lab 2 · Stages and a user

**1.** Build the image this course ships. Its [Dockerfile](../sample-app/Dockerfile) is the one from concept 1:

```bash
docker build -t helpdesk:slim sample-app
```

**2.** Ask the same questions:

```bash
docker run --rm helpdesk:slim id
docker run --rm helpdesk:slim ls
docker run --rm helpdesk:slim pytest --version
```

```text
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
app
data
requirements.txt
docker: Error response from daemon: ... exec: "pytest": executable file not found in $PATH
```

A normal user, no tests, no `pytest`. The error is the good news.

**3.** It still has a toolbox:

```bash
docker run --rm helpdesk:slim sh -c 'for t in sh pip apt-get; do command -v $t; done'
```

```text
/usr/bin/sh
/usr/local/bin/pip
/usr/bin/apt-get
```

A shell, a Python package installer and a system package installer. The app uses none of them.

### Lab 3 · A hardened base

This is where the lab ends:

<p align="center">
  <img src="images/card-image.svg" alt="Terminal session from lesson 08: the same app as three images, from 1.76 GB to 166 MB, and the hardened image still answers pip --version." width="100%">
</p>

**1.** Read [`code/Dockerfile.hardened`](code/Dockerfile.hardened). The build stage uses the `-dev` image, which has a shell and can install packages. The runtime stage gets only the result:

```dockerfile
FROM dhi.io/python:3.15-dev AS build
WORKDIR /app
RUN python -m venv --without-pip /opt/venv
COPY requirements.txt .
RUN pip --python /opt/venv/bin/python install --no-cache-dir -r requirements.txt

FROM dhi.io/python:3.15 AS runtime
...
COPY --from=build /opt/venv /opt/venv
COPY app ./app
COPY data ./data
```

**2.** Build it:

```bash
docker build -f 08-the-image/code/Dockerfile.hardened -t helpdesk:hardened sample-app
```

**3.** There is no `id` command to ask, so ask Python. Then ask for a shell:

```bash
docker run --rm helpdesk:hardened python -c "import os; print('uid', os.getuid())"
docker run --rm --entrypoint sh helpdesk:hardened
```

```text
uid 65532
docker: Error response from daemon: ... exec: "sh": executable file not found in $PATH
```

Not root, and the Dockerfile has no `USER` line: the base image decided it. No shell at all.

**4.** We expected no `pip` either. There is one:

```bash
docker run --rm helpdesk:hardened pip --version
```

```text
pip 26.3 from /usr/lib/python3/dist-packages/pip (python 3.15)
```

"Hardened" is a word. What the image contains is something you check.

**5.** Compare the three:

```bash
docker image ls helpdesk
```

```text
IMAGE                  ID             DISK USAGE   CONTENT SIZE   EXTRA
helpdesk:first-draft   678922895fe4       1.76GB          456MB
helpdesk:hardened      2b8f2a1c9e4e        166MB         36.5MB
helpdesk:slim          29f484c84aa2        241MB         57.3MB
```

The same app, from 1.76 GB to 166 MB.

### Lab 4 · Scan, then read

**1.** Scan the three images:

```bash
docker scout quickview helpdesk:first-draft
docker scout quickview helpdesk:slim
docker scout quickview helpdesk:hardened
```

Each one prints a line like this. `C`, `H`, `M` and `L` are critical, high, medium and low:

```text
 Target             │  helpdesk:first-draft  │    0C    12H    35M   230L    17?
```

Ours, side by side:

| Image | Packages | Critical | High | Medium | Low |
|---|---|---|---|---|---|
| `helpdesk:first-draft` | 665 | 0 | 12 | 35 | 230 |
| `helpdesk:slim` | 167 | 0 | 6 | 4 | 29 |
| `helpdesk:hardened` | 112 | **1** | **16** | 57 | 20 |

The first step down is what you would expect. The second is not: **the hardened image has more critical and high findings than the slim one**. We ran it again with Scout CLI 1.30.0 and got the same numbers for the slim and the hardened images. So read the list.

**2.** See which packages carry them:

```bash
docker scout cves --only-severity critical,high --format only-packages --only-vuln-packages helpdesk:slim
docker scout cves --only-severity critical,high --format only-packages --only-vuln-packages helpdesk:hardened
```

```text
    Name    │ Version │ Type │       Vulnerabilities
 msgpack    │ 1.1.2   │ pypi │    0C     3H     0M     0L
 setuptools │ 70.3.0  │ pypi │    0C     1H     0M     0L
 urllib3    │ 2.7.0   │ pypi │    0C     2H     0M     0L
```

```text
        Name        │           Version           │ Type │       Vulnerabilities
 expat              │ 2.9.0-1~deb13u1+dhi3        │ deb  │    0C     2H     0M     0L
 ncurses            │ 6.5+20250216-2+deb13u0+dhi5 │ deb  │    0C     2H     0M     0L
 openssl            │ 3.5.9-1~deb13u1+dhi2        │ deb  │    0C     2H     0M     0L
 python3-pip        │ 26.3-0                      │ deb  │    0C     2H     0M     0L
 python3-setuptools │ 84.2.1-1                    │ deb  │    0C     3H     0M     0L
 python3-wheel      │ 0.48.0-1                    │ deb  │    1C     3H     0M     0L
 setuptools         │ 70.3.0                      │ pypi │    0C     1H     0M     0L
 sqlite3            │ 3.46.1-7+deb13u2+dhi4       │ deb  │    0C     1H     0M     0L
```

What we found when we followed each list:

- **Slim:** none of the three is a dependency of the app. They are the copies that `pip` carries inside itself: `pip`'s own `vendor.txt` in that image lists exactly `msgpack==1.1.2`, `urllib3==2.7.0` and `setuptools==70.3.0`. All six findings are in a tool the running app never uses.
- **Hardened:** the critical one and nine of the sixteen highs are in `pip`, `setuptools` and `wheel`: packaging tools, like the `pip` that step 4 of Lab 3 found. The rest are in system libraries.
- **Same library, two ratings.** Both images are built from SQLite `3.46.1-7+deb13u2` (the hardened one adds its own suffix). For the same CVE the report says *low* on the Debian package and *high* on the hardened one. Both are built from OpenSSL `3.5.9-1~deb13u1`, and the two OpenSSL highs do not appear in the slim report at all. The packages come from two publishers, each with its own list of advisories.

That last point is concept 4. The two columns of numbers do not measure the same thing, so "16 against 6" does not tell you which image is safer.

> **Two weeks later.** We built and scanned the three images again on December 17, 2026:
>
> | Image | Packages | Critical | High | Medium | Low |
> |---|---|---|---|---|---|
> | `helpdesk:first-draft` | 663 | 2 | 24 | 76 | 252 |
> | `helpdesk:slim` | 167 | 2 | 3 | 6 | 29 |
> | `helpdesk:hardened` | 113 | 0 | 12 | 26 | 14 |
>
> The picture moved. The two criticals are now in the slim image, both in `perl` and with no fix, and the hardened one has none. The hardened image still has more highs than the slim one, 12 against 3. The answer of step 3 did not change: one finding with a fix, `setuptools` 70.3.0. Nobody changed these Dockerfiles in between. The lists of known vulnerabilities changed, and so did the base images behind the tags.

**3.** Ask the question that gives you work to do: which of these have a fix?

```bash
docker scout cves --only-severity critical,high --only-fixed helpdesk:hardened
```

```text
   0C     1H     0M     0L  setuptools 70.3.0
pkg:pypi/setuptools@70.3.0

    x HIGH CVE-2025-47273 [Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')]
      ...
      Affected range : <78.1.1
      Fixed version  : 78.1.1
      ...

1 vulnerability found in 1 package
```

One. The other findings, the critical one included, say `Fixed version : not fixed`: there is no version to update to today.

Docker also publishes its own statement for each finding of the hardened base, in a format called [VEX](https://docs.docker.com/dhi/core-concepts/vex/). We read them with `docker scout vex get registry://dhi.io/python:3.15 --output vex.json`. For the ten different critical and high CVEs of our image, three said *affected*, three *under investigation*, two had different answers for different packages, and two had no statement. So the publisher does not claim zero either. It tells you where it stands on each one, which is more than a count.

### Lab 5 · Run it with less

The image decides what is inside. **You** decide how it runs.

**1.** Start the hardened image with a read-only filesystem, no Linux capabilities and no way to gain privileges:

```bash
docker run -d --rm --name helpdesk-locked --read-only --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:8000:8000 helpdesk:hardened
curl -s http://127.0.0.1:8000/
docker exec helpdesk-locked python -c "open('/app/x', 'w')"
docker stop helpdesk-locked
```

```text
5b86a18534a285e2645b6fc9307f5dfbdc9aee4c745860cc9264c50e882dd1ca
{"name":"HelpDesk Assistant","docs":"/docs"}
Traceback (most recent call last):
  ...
OSError: [Errno 30] Read-only file system: '/app/x'
helpdesk-locked
```

The app answers, and it cannot write to its own folder. In Windows PowerShell write `curl.exe` instead of `curl`.

**2.** The network is the same story. The image does not limit it; the run does:

```bash
docker run --rm helpdesk:hardened python -c "import urllib.request as u; print(u.urlopen('https://example.com').status)"
docker run --rm --network none helpdesk:hardened python -c "import urllib.request as u; print(u.urlopen('https://example.com').status)"
```

```text
200
Traceback (most recent call last):
  ...
urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>
```

A hardened image reached the internet without asking. This is why lessons 02 to 07 put a policy **outside** the thing that runs.

**3.** Read the digest behind a tag:

```bash
docker buildx imagetools inspect dhi.io/python:3.15 --format '{{.Manifest.Digest}}'
```

```text
sha256:e8b42dfa624fca10140536ae2244c711c772f8fd03ee2f860bfb482299a05f1d
```

Yours may be different: a tag moves. Written as `FROM dhi.io/python:3.15@sha256:...`, the base stops moving. That is safer and it is also a job: a pinned base gets no fixes until somebody changes the line, so pin it only if something (Dependabot, for example) proposes the updates.

### Clean up

```bash
docker image rm helpdesk:first-draft helpdesk:slim helpdesk:hardened
```

---

## Challenge

1. **Fix the first draft without changing its base.** Add a `USER`, and copy only what the app needs. Measure it again with Lab 1. What is still there?
2. **Read the publisher's statements.** Get the VEX file with the command of Lab 4 and find what it says about the critical finding of your scan.
3. **Remove the fixable one.** One high finding has a fix. Find where that `setuptools` copy lives in the image. We did not find it.
4. **Ask an agent.** In a sandbox from [lesson 03](../03-agent-at-work/), ask your agent for a Dockerfile for the sample app, without showing it ours. Measure what it wrote with Labs 1 and 4.

## Knowledge check

<details>
<summary>1. The slim image has 6 high findings and the hardened one has 16. Which is safer?</summary>

The numbers do not answer that. The packages come from two publishers that rate the same flaws differently. Compare what each image contains, which findings have a fix, and what the publisher says about the others.
</details>

<details>
<summary>2. Why does the runtime stage not have <code>pytest</code>, if the Dockerfile installs it?</summary>

It is installed in the <code>test</code> stage. Only the last stage becomes the image, and the runtime stage starts from <code>base</code>, not from <code>test</code>.
</details>

<details>
<summary>3. The hardened image has no shell. Can code inside it still reach the internet?</summary>

Yes. We got a <code>200</code> from <code>example.com</code>. The image decides what is inside; the network is decided by whoever runs it, with <code>--network</code> or a sandbox policy.
</details>

<details>
<summary>4. What do you gain and what do you take on when you pin a base image by digest?</summary>

You gain a base that cannot change under you. You take on the updates: no fix arrives until somebody changes the digest.
</details>

## Resources

- [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/) and [Dockerfile best practices](https://docs.docker.com/build/building/best-practices/)
- [Docker Hardened Images](https://docs.docker.com/dhi/) and [how they use VEX](https://docs.docker.com/dhi/core-concepts/vex/)
- [Docker Scout](https://docs.docker.com/scout/)
- [Docker Engine security](https://docs.docker.com/engine/security/): capabilities, read-only containers and the rest of the runtime flags

## Next lesson

[09 · Local Models](../09-local-models/)
