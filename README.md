<p align="center">
  <img src="images/banner.svg" alt="Docker AI for Beginners" width="100%">
</p>

# Docker AI for Beginners

**Give a coding agent autonomy. Then prove what it can and cannot do.**

[![CI](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml/badge.svg)](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![sbx 0.55 or later](https://img.shields.io/badge/sbx-0.55%2B-1f6feb.svg)](00-setup/) [![What has been tested](https://img.shields.io/badge/labs-see%20what%20was%20run-2da44e.svg)](docs/lab-validation.md)

**English** | [Español](README.es.md)

Coding agents choose what to run, what to read and what to change. Approving every command defeats the purpose; approving none of them is a risk. This course teaches the third option: put the agent inside a boundary, and verify the boundary yourself.

The boundary is [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) (`sbx`): each agent runs in its own microVM, with its own Docker and only the network you allow.

## How it works

The agent shares one folder with you, and everything it sends goes through a proxy on your machine that applies your rules:

<p align="center">
  <img src="images/how-it-works.svg" alt="How a sandbox works. On your machine: your project folder, the only one it shares; a proxy with your network policy that checks every request and adds your key only on requests to the agent's provider; and your real keys, which never enter the sandbox. In the sandbox, its own microVM: the coding agent, free to use sudo, packages and Docker, and its own Docker. The internet gets only what the policy allows. What this does not protect: the shared folder, your data on allowed sites, and what an allowed key can do." width="100%">
</p>

## See it in five minutes

With [`sbx` installed and signed in](00-setup/), this script creates a sandbox with no AI inside, shows you its boundary and its network rules, and removes it at the end. It needs no API key and no agent account:

```bash
git clone https://github.com/ppiova/docker-ai-for-beginners.git
cd docker-ai-for-beginners
./02-first-sandbox/code/policy-lab.sh
```

If you have never used `sbx`, choose a network preset first with `sbx policy init balanced`. [Lesson 02](02-first-sandbox/) does the same, step by step. This is part of what you will see:

<p align="center">
  <img src="images/card-policy.svg" alt="Terminal session from lesson 02: a request from the sandbox to example.com is blocked, a rule allows it for that sandbox only, and the same request then returns 200." width="100%">
</p>

<details>
<summary>On Windows</summary>

Run the script from Git Bash, or use `02-first-sandbox\code\policy-lab.ps1` in PowerShell. If PowerShell says that running scripts is disabled, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\02-first-sandbox\code\policy-lab.ps1
```

</details>

Every lesson also starts with a five-minute path, for when you have only a few minutes.

## The trust contract

Every lesson answers the same four questions, and gives you a command to check each answer:

1. What am I trusting?
2. What can the agent see?
3. Where can it connect?
4. **What does this *not* protect?**

## Lessons

<p align="center">
  <img src="images/course-map.svg" alt="The course map: twelve lessons in order, colored by pillar, each with what it needs: 00 Setup, 01 Agents act, 02 Your first sandbox, 03 An agent at work, 04 Review its work, 05 Sandboxes with your editor, 06 Cloud Sandboxes, 07 Your model in Azure, 08 The image, 09 Local models, 10 Tools with MCP, 11 Your trust contract." width="100%">
</p>

Follow them in order; 06 and 07 are optional. The whole course takes about 7 hours, or about 6 without the optional lessons. All lessons share one example, the [HelpDesk Assistant](sample-app/), a small Python API that coding agents improve from inside sandboxes.

| # | Lesson | You will | Pillar | Time | Needs |
|---|---|---|---|---|---|
| 00 | [Setup](00-setup/) | Install the tools and run the sample app | Basics | 15 min | Docker |
| 01 | [Agents Act](01-agents-act/) | See, in five experiments, why a container is not enough | Basics | 20 min | Docker |
| 02 | [Your First Sandbox](02-first-sandbox/) | Look inside a microVM and control its network | Runtime | 25 min | `sbx`, Docker |
| 03 | [An Agent at Work](03-agent-at-work/) | Let an agent work with keys it can't read, and review before you trust | Runtime | 30 min | `sbx`, an agent account |
| 04 | [Review Its Work](04-review-its-work/) | Keep agents out of your repository with clone mode | Runtime | 25 min | `sbx`, an agent account |
| 05 | [Sandboxes with Your Editor](05-your-editor/) *(experimental)* | Use Zed, VS Code + Cline or Aider with a sandbox | Runtime | 40 min | `sbx`, an editor, an API key |
| 06 | [Cloud Sandboxes](06-cloud/) *(optional)* | Start on your laptop, finish in the cloud | Runtime | 45 min | A **paid** service: credit card required |
| 07 | [Your Model in Azure, Without Keys](07-azure-foundry/) *(optional)* | Run the agent on a model in Microsoft Foundry, with Entra ID and no API key | Ecosystem | 45 min | A **paid** Azure subscription |
| 08 | [The Image](08-the-image/) | Measure three images of the same app, and read a vulnerability scan as a list instead of a score | Supply chain | 40 min | Docker, a free Docker account |
| 09 | [Local Models](09-local-models/) *(experimental)* | Run the agent on a model on your machine, and prove where the prompt went | Ecosystem | 60 min | `sbx`, 1 GB of disk and 13 GB more for Lab 5, no API key |
| 10 | [Tools with MCP](10-tools-mcp/) | Give an agent a tool without giving it the token, and choose which tools a sandbox gets | Ecosystem | 45 min | `sbx`, Docker, no API key |
| 11 | [Capstone: Your Trust Contract](11-capstone/) | Write what you believe about an agent as claims with checks, prove them, and break them on purpose | All three | 40 min | `sbx`, Docker, no API key |

**Extra, after the capstone.** The lessons above are about the agent; this one is about your app.

| # | Lesson | You will | Pillar | Time | Needs |
|---|---|---|---|---|---|
| 12 | [Your App on a Local Model](12-app-local-model/) | Give the sample app a model on your machine with Compose, and check who else can call it | Ecosystem | 45 min | Docker Desktop with Model Runner, 5 GB of disk and 12 GB more for Lab 6, no API key |

The three pillars, a trusted runtime, a trusted ecosystem and a trusted supply chain, come from [Docker's own description](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) of trust for agents. What may come later is in the [roadmap](ROADMAP.md).

## Is this for you?

- You use, or want to use, coding agents, and you are comfortable with a terminal and Git.
- You don't need to know Docker in depth. If containers are new to you, do the [official Get Started](https://docs.docker.com/get-started/) first.
- You can choose your agent: lesson 03 was run with Claude Code and Codex, lesson 04 with Claude Code. OpenCode has not been run yet.
- The labs were run on Windows 11: lessons 01 to 04, 06 to 11 and the extra lesson 12 for real, 05 in part. Lesson 06 ran on a paid plan. See [what has been tested](docs/lab-validation.md). Runs on macOS and Linux are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Resources

- The article that presents the course: [4 questions to ask before you trust a coding agent](https://www.linkedin.com/pulse/4-questions-ask-before-you-trust-coding-agent-pablo-piovano-jfjde/) (LinkedIn)
- [Docker Sandboxes documentation](https://docs.docker.com/ai/sandboxes/) and [releases](https://github.com/docker/sbx-releases)
- From the Docker blog: [Docker Sandboxes vs. Containers](https://www.docker.com/blog/docker-sandboxes-vs-containers/) and [Why MicroVMs](https://www.docker.com/blog/why-microvms-the-architecture-behind-docker-sandboxes/)
- [Docker for Local AI Development](https://www.linkedin.com/learning/docker-for-local-ai-app-development-build-lightweight-containerized-ai-applications) by [Rami Krispin](https://www.linkedin.com/in/rami-krispin/) (LinkedIn Learning)
- [AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners) and [MCP for Beginners](https://github.com/microsoft/mcp-for-beginners) by Microsoft, which inspired the format of this course

## Contributing

Stuck on a lab, or have a question? Ask in [Discussions](https://github.com/ppiova/docker-ai-for-beginners/discussions), in English or Spanish.

Found a broken command? See [CONTRIBUTING.md](CONTRIBUTING.md). Results from real machines are the most useful contribution right now.

## Author

Written by Pablo Piovano, [Docker Captain](https://www.docker.com/contributors/pablo-piovano/) and [Microsoft MVP](https://mvp.microsoft.com/en-US/mvp/profile/33e06bb6-ccb0-ec11-983f-000d3a1017e3). Connect on [LinkedIn](https://www.linkedin.com/in/ppiova/) or follow [@ppiova](https://github.com/ppiova) on GitHub.

## License

[MIT](LICENSE). Docker and the Docker logo are trademarks or registered trademarks of Docker, Inc. in the United States and/or other countries, and the logo in the banner is used with Docker's permission. This is an independent community project. It is not affiliated with, sponsored by or endorsed by Docker, Inc.
