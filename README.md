<p align="center">
  <img src="images/banner.svg" alt="Docker AI for Beginners" width="100%">
</p>

# Docker AI for Beginners

**Give a coding agent autonomy. Then prove what it can and cannot do.**

[![CI](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml/badge.svg)](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![sbx 0.55 or later](https://img.shields.io/badge/sbx-0.55%2B-1f6feb.svg)](00-setup/) [![What has been tested](https://img.shields.io/badge/labs-see%20what%20was%20run-2da44e.svg)](docs/lab-validation.md)

**English** | [Español](README.es.md)

Coding agents choose what to run, what to read and what to change. Approving every command defeats the purpose; approving none of them is a risk. This course teaches the third option: put the agent inside a boundary, and verify the boundary yourself.

<p align="center">
  <img src="images/card-policy.svg" alt="Terminal session from lesson 02: a request from the sandbox to example.com is blocked, a rule allows it for that sandbox only, and the same request then returns 200." width="100%">
</p>

> ⚠️ **Early release.** Lessons 00 to 11 are written. Lessons 01 to 04 and 07 to 11 have been run for real on Windows; 04 and 07 against a real Microsoft Foundry resource. 05 has been run in part, and 06 has **not** been run. See [what has been tested](docs/lab-validation.md).

## See it in five minutes

With [`sbx` installed and signed in](00-setup/), this script creates a sandbox with no AI inside, shows you its boundary and its network rules, and removes it at the end:

```bash
git clone https://github.com/ppiova/docker-ai-for-beginners.git
cd docker-ai-for-beginners
./02-first-sandbox/code/policy-lab.sh
```

It needs no API key and no agent account. If you have never used `sbx`, choose a network preset first with `sbx policy init balanced`. On Windows run it from Git Bash, or use `02-first-sandbox\code\policy-lab.ps1` in PowerShell (if it says running scripts is disabled, run `powershell -ExecutionPolicy Bypass -File .\02-first-sandbox\code\policy-lab.ps1`). [Lesson 02](02-first-sandbox/) does the same, step by step.

Every lesson also starts with a five-minute path, for when you have only a few minutes.

## How it works

The agent runs in its own microVM. It shares one folder with you, and everything it sends goes through a proxy on your machine that applies your rules:

<p align="center">
  <img src="images/how-it-works.svg" alt="How a sandbox works. On your machine: your project folder, the only one it shares; a proxy with your network policy that checks every request and adds your key only on requests to the agent's provider; and your real keys, which never enter the sandbox. In the sandbox, its own microVM: the coding agent, free to use sudo, packages and Docker, and its own Docker. The internet gets only what the policy allows. What this does not protect: the shared folder, your data on allowed sites, and what an allowed key can do." width="100%">
</p>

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

| # | Lesson | You will | Needs |
|---|---|---|---|
| 00 | [Setup](00-setup/) | Install the tools and run the sample app | Docker |
| 01 | [Agents Act](01-agents-act/) | See, in five experiments, why a container is not enough | Docker |
| | **Trusted runtime** | | |
| 02 | [Your First Sandbox](02-first-sandbox/) | Look inside a microVM and control its network | `sbx`, Docker |
| 03 | [An Agent at Work](03-agent-at-work/) | Let an agent work with keys it can't read, and review before you trust | `sbx`, an agent account |
| 04 | [Review Its Work](04-review-its-work/) | Keep agents out of your repository with clone mode | `sbx`, an agent account |
| 05 | [Sandboxes with Your Editor](05-your-editor/) *(experimental)* | Use Zed, VS Code + Cline or Aider with a sandbox | `sbx`, an editor, an API key |
| 06 | [Cloud Sandboxes](06-cloud/) *(optional)* | Start on your laptop, finish in the cloud | A **paid** service: credit card required |
| | **Trusted ecosystem** | | |
| 07 | [Your Model in Azure, Without Keys](07-azure-foundry/) *(optional)* | Run the agent on a model in Microsoft Foundry, with Entra ID and no API key | A **paid** Azure subscription |
| | **Trusted supply chain** | | |
| 08 | [The Image](08-the-image/) | Measure three images of the same app, and read a vulnerability scan as a list instead of a score | Docker, a free Docker account |
| | **Trusted ecosystem** | | |
| 09 | [Local Models](09-local-models/) *(experimental)* | Run the agent on a model on your machine, and prove where the prompt went | `sbx`, 5 GB of disk, no API key |
| 10 | [Tools with MCP](10-tools-mcp/) | Give an agent a tool without giving it the token, and choose which tools a sandbox gets | `sbx`, Docker, no API key |
| | **All three pillars** | | |
| 11 | [Capstone: Your Trust Contract](11-capstone/) | Write what you believe about an agent as claims with checks, prove them, and break them on purpose | `sbx`, Docker, no API key |

The three pillars come from [Docker's own description](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) of trust for agents. What may come later is in the [roadmap](ROADMAP.md).

Follow them in order. All lessons share one example, the [HelpDesk Assistant](sample-app/), a small Python API that coding agents improve from inside sandboxes.

## Is this for you?

- You use, or want to use, coding agents, and you are comfortable with a terminal and Git.
- You don't need to know Docker in depth. If containers are new to you, do the [official Get Started](https://docs.docker.com/get-started/) first.
- You can choose your agent: lesson 03 was run with Claude Code and Codex, lesson 04 with Claude Code. OpenCode has not been run yet.

## Resources

- [Docker Sandboxes documentation](https://docs.docker.com/ai/sandboxes/) and [releases](https://github.com/docker/sbx-releases)
- [Docker for Local AI Development (LinkedIn Learning)](https://www.linkedin.com/learning/docker-for-local-ai-app-development-build-lightweight-containerized-ai-applications)
- [AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners) and [MCP for Beginners](https://github.com/microsoft/mcp-for-beginners) by Microsoft, which inspired the format of this course

## Contributing

Stuck on a lab, or have a question? Ask in [Discussions](https://github.com/ppiova/docker-ai-for-beginners/discussions), in English or Spanish.

Found a broken command? See [CONTRIBUTING.md](CONTRIBUTING.md). Results from real machines are the most useful contribution right now.

## Author

Written by Pablo Piovano ([@ppiova](https://github.com/ppiova)), [Docker Captain](https://www.docker.com/contributors/pablo-piovano/).

## License

[MIT](LICENSE). Docker and the Docker logo are trademarks or registered trademarks of Docker, Inc. in the United States and/or other countries. This is an independent community project. It is not affiliated with, sponsored by or endorsed by Docker, Inc.
