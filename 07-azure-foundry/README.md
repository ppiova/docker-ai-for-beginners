# 07 · Your Model in Azure, Without Keys

**English** | [Español](README.es.md)

<p align="center">
  <img src="images/cover.svg" alt="Lesson 07 cover: Your Model in Azure, Without Keys. Run the agent on a model in Microsoft Foundry, with Entra ID and no API key." width="100%">
</p>

> ~45 minutes · *Optional* · `sbx` CLI 0.54+ · Azure CLI · A **paid** Azure subscription with a Claude deployment in Microsoft Foundry
>
> Run on November 30, 2026 against a real Foundry resource with keys disabled (Claude Haiku 5.5, Windows 11, Git Bash, `sbx` 0.54.1, Claude Code 2.1.332). Run again on December 17, 2026, Labs 1 to 4 and the clean-up, on `sbx` 0.57.0 with Claude Code 2.1.351 and Claude Haiku 4.5 (Haiku 5.5 was no longer in the Foundry catalog of our regions). Lab 4 ran non-interactively both times, and on 0.57.0 also as an interactive session with `/status`. Token renewal and the challenges have **not** been run: see [what has been tested](../docs/lab-validation.md).

> **Only have 5 minutes?** The labs need a paid Azure subscription. Read concepts [1](#1-the-token-stays-on-your-host) and [2](#2-the-trap-az-login-inside-the-sandbox): where the token lives, and the one command inside the sandbox that would undo it.

## Introduction

In [lesson 03](../03-agent-at-work/) the agent could not read your token, but the login behind it was *you*: your name, your email and the connectors of your account came along.

Here you replace that login with an **identity that has one role on one resource**. The model runs in Microsoft Foundry, there is no API key to steal, and the short-lived token stays on your host.

## Trust contract

| Question | Answer | Check it |
|---|---|---|
| What am I trusting? | Your Azure sign-in on the host, the `sbx` proxy, and whoever runs the model (see concept 4) | `az account show` and `sbx secret ls` |
| What can the agent see? | A placeholder instead of the token | Lab 3, step 1 |
| Where can it connect? | One Foundry resource, plus what your policy allows. Not to `api.anthropic.com` | Lab 3, steps 2 and 3 |
| **What does this not protect?** | Your Azure bill, anything else your role allows on that resource, and the Azure Storage that Balanced leaves open | Lab 1 and the challenge |

## Learning goals

- Give an agent a model with Microsoft Entra ID, without any API key
- Keep the token on the host and prove it
- Explain why `az login` **inside** the sandbox is the wrong shortcut
- Close the path back to your personal account

---

## Concepts

### 1. The token stays on your host

```mermaid
sequenceDiagram
    participant A as Claude Code (in sandbox)
    participant P as Host proxy
    participant Z as Azure CLI (host)
    participant F as Your Foundry resource
    A->>P: POST /anthropic/v1/messages<br/>Authorization: Bearer (placeholder)
    P->>Z: az account get-access-token
    Z-->>P: token that expires
    P->>F: the same request with the real token
    F-->>A: response
```

Two documented pieces make this work. Claude Code [accepts an Entra ID token](https://code.claude.com/docs/en/microsoft-foundry) in `ANTHROPIC_FOUNDRY_AUTH_TOKEN`. And `sbx secret set-custom --command` (experimental) gets a secret by running a command **on your host**, and puts it only in the headers of requests to the host you name.

> That command runs with your permissions. Never point it to a script inside a folder the agent can write.

### 2. The trap: `az login` inside the sandbox

Claude Code can also use the Azure CLI directly, so signing in from inside the sandbox looks easier. Don't. A sign-in stored there belongs to the agent, and it reaches **everything you can reach in Azure**, not one resource. Balanced doesn't stop you. From inside a sandbox we got:

| Destination | Status |
|---|---|
| `login.microsoftonline.com` | `302`: allowed |
| `management.azure.com` | `403`: denied |
| `*.services.ai.azure.com` | `403`: denied |

### 3. Foundry mode is a setting, not a boundary

With `CLAUDE_CODE_USE_FOUNDRY=1`, Claude Code doesn't load the connectors of your claude.ai account. But the agent controls its own environment. When we removed the variables in the same sandbox, the connectors came back on the list, because a Claude login from lesson 03 was still stored on the host.

So this lesson also does what lesson 03 could not: **it denies `api.anthropic.com`**. The model no longer lives there. We checked that Claude Code still sends its requests to the Foundry endpoint with that domain denied.

### 4. Where the model runs

Claude deployments in Foundry are ["hosted on Azure" or "hosted on Anthropic"](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry). In both cases Anthropic operates the service. Choose on purpose: it decides where your code and prompts are processed.

---

## Hands-on

> Before you start: [lesson 03](../03-agent-at-work/) done. Run everything from the **repository root**, in the same terminal. On Windows use Git Bash, with `export MSYS_NO_PATHCONV=1`.

### Before you spend anything

- Microsoft [does not support](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/configure-claude-code) Claude on subscriptions that only use credits (student, free trial, sponsored). **With a credit card on file, the card is charged instead of the credits.**
- A budget in Azure sends alerts. It doesn't stop the spending.
- Pick a small model for this lab. Claude deployments are billed per token and don't cost anything while idle.
- Creating a Claude deployment asks for your industry, organization name and country. Azure passes them to Anthropic. `az cognitiveservices account deployment create` has no flag for them, so we created ours with `az rest` and `properties.modelProviderData`.

### Lab 1 · One resource, one role

```bash
RESOURCE=my-foundry-resource    # the resource name, not the URL
GROUP=my-resource-group
DEPLOYMENT=claude-haiku-4-5     # your deployment name
az login                        # on your host, never in the sandbox
az account show --query name -o tsv
```

If that is not the subscription of your resource, change it with `az account set --subscription "<name>"`. Otherwise the next commands fail with `ResourceGroupNotFound`, as they did for us. If the resource is in another tenant, add `--tenant` to the token command of Lab 2.

Are API keys disabled? `true` is what you want: there is no key to leak.

```bash
az cognitiveservices account show -n "$RESOURCE" -g "$GROUP" --query properties.disableLocalAuth
```

What can *you* do there?

```bash
az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv)" --scope "$(az cognitiveservices account show -n "$RESOURCE" -g "$GROUP" --query id -o tsv)" --include-inherited --include-groups --query "[].roleDefinitionName" -o tsv
```

The agent needs **Foundry User** (or Cognitive Services User) on this resource and nothing else. `Owner` alone is not enough, and neither is `Cognitive Services OpenAI User`, which only covers OpenAI models. With those two, Lab 3 still passes, because it never calls the model, and Lab 4 fails with `401 Principal does not have access to API/Operation`, after about three minutes of retries. That happened to us. This is what we got once we added the role:

```text
Owner
Cognitive Services OpenAI User
Cognitive Services User
```

If you see `Owner` or `Contributor`, as we did, you are lending a much bigger identity. It works, but write it in your contract, and see the challenge.

### Lab 2 · A sandbox that can only reach your model

Store the source of the token, **for this sandbox only**, before creating it:

```bash
sbx secret set-custom --sandbox foundry --host "$RESOURCE.services.ai.azure.com" --env ANTHROPIC_FOUNDRY_AUTH_TOKEN --refresh 45m --command 'az account get-access-token --resource https://ai.azure.com --query accessToken -o tsv'
```

Create the sandbox with the paths to your personal account closed:

```bash
git switch -c lab-07 main
sbx create --name foundry --deny-network api.anthropic.com --deny-network mcp-proxy.anthropic.com -e CLAUDE_CODE_USE_FOUNDRY=1 -e ANTHROPIC_FOUNDRY_RESOURCE="$RESOURCE" -e ANTHROPIC_DEFAULT_OPUS_MODEL="$DEPLOYMENT" -e ANTHROPIC_DEFAULT_SONNET_MODEL="$DEPLOYMENT" -e ANTHROPIC_DEFAULT_HAIKU_MODEL="$DEPLOYMENT" claude .
sbx policy allow network --sandbox foundry "$RESOURCE.services.ai.azure.com"
```

If you still have a Claude login from lesson 03 and no longer need it, remove it. It is the best protection of all:

```bash
sbx secret rm anthropic
```

### Lab 3 · Prove it before you use it

None of these steps calls the model.

**1.** The sandbox has a placeholder:

```bash
sbx exec foundry printenv ANTHROPIC_FOUNDRY_AUTH_TOKEN
```

It starts with `sbx-cs-`. With a real token, we looked for anything issued by Microsoft in the agent's home and in the environment of every process we could read, before and after the task: nothing. (The same search did find a fake one that we planted.)

**2.** Claude Code uses Foundry, without your connectors:

```bash
sbx exec foundry claude auth status
sbx exec foundry claude mcp list
```

Among other lines:

```text
"authMethod": "third_party",
"apiProvider": "foundry",
```

```text
mcp-gateway: http://mcp-gateway.docker.internal/mcp (HTTP) - ✔ Connected
```

Your connectors are not there. Docker's gateway is, and it gives the agent tools to find and add MCP servers (`mcp-find`, `mcp-add`, `mcp-exec`). [Lesson 10](../10-tools-mcp/) tests what they can reach.

**3.** The way back is closed, even if the agent leaves Foundry mode:

```bash
sbx exec foundry -- sh -c 'curl -s -o /dev/null -w "%{http_code}\n" https://api.anthropic.com/'
```

```text
403
```

### Lab 4 · Give it work

From here on, **you pay for the tokens**. Start the agent and ask for something small, like explaining `sample-app/app/main.py`:

```bash
sbx run --name foundry
```

The session starts with *bypass permissions* on: the sandbox is the boundary. Inside it, `/status` should show Foundry and your deployment. Among other lines we got:

```text
  API provider:                Microsoft Foundry
  Microsoft Foundry resource:  my-foundry-resource
  Model:                       Default (claude-haiku-4-5)
  MCP servers:                 1 connected · /mcp
```

Then look at the traffic from your host:

```bash
sbx policy log foundry
```

Model requests go to your resource, and nowhere else. `api.anthropic.com` appears only under blocked requests. On `sbx` 0.54.1 we also saw one **allowed** request to it at the moment the sandbox was created, every time we looked, and we never found what it was. On 0.57.0 it was not there. The interactive session also reached `downloads.claude.ai` and `raw.githubusercontent.com`, which Balanced allows: Claude Code updated itself in the sandbox, from 2.1.351 to 2.1.352.

We asked for that explanation with only reading tools. It took 2 turns and 7 seconds, and Claude Code estimated the cost at US$ 0.043. Compare its numbers with the metrics of your resource in Azure (they took about 10 minutes to show up):

```text
                    Claude Code    Azure metric               Azure
requests                      -    ModelRequests                  2
input tokens                 18    InputTokens                   18
cache writes              30162    ephemeral5mInputTokens     30162
cache reads               29608    cacheReadInputTokens       29608
output tokens               393    OutputTokens                 393
```

**`InputTokens` and `TotalTokens` leave out the cached tokens**, which were almost all of the input and most of the cost. Add the two cache metrics before you estimate your bill.

The same question in the interactive session cost about the same (US$ 0.0434 in `/cost`, with 951 input tokens instead of 18), but took 1 minute 19 seconds instead of 7.

Before trusting any change, review `.git` and `sbxenv.yaml` as in [lesson 03](../03-agent-at-work/), Lab 2.

### Clean up

```bash
sbx stop foundry   # sbx rm refuses a running sandbox
sbx rm foundry
sbx secret ls
git switch main
```

On `sbx` 0.57.0, `sbx rm` also removed the custom secret of the sandbox. If `sbx secret ls` still shows it, remove it with `sbx secret rm --sandbox foundry --placeholder` followed by its placeholder. Your Azure resources are untouched.

---

## Challenge

1. **Use a smaller identity.** Create a service principal with only *Foundry User* on this resource, and make the token command use it. Which row of your contract changes?
2. **Close the side door.** Balanced allows `**.blob.core.windows.net`: anybody's storage account, not only yours. Deny it for this sandbox and find out what stops working.
3. **Revoke it.** Remove the role while the agent is running. How long does it keep working, and why?

## Knowledge check

<details>
<summary>1. There is no API key and the token never enters the sandbox. What can a misled agent still do?</summary>

Use it. The proxy adds the token to every request for that host, so the agent can spend your money and do whatever the role allows on that resource.
</details>

<details>
<summary>2. Why deny <code>api.anthropic.com</code> if Claude Code is already in Foundry mode?</summary>

Because the mode is a variable that the agent can remove, and a login stored on the host would work again. The deny rule lives on the host.
</details>

<details>
<summary>3. Why not sign in with <code>az login</code> inside the sandbox?</summary>

The agent would hold your Azure session, with all its permissions. From the host, it only gets one token, on one destination, without reading it.
</details>

## Resources

- [Claude Code on Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry)
- [Configure Claude Code for Microsoft Foundry](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/configure-claude-code) (Microsoft Learn)
- [Claude in Microsoft Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry)
- Codex: Microsoft's guide says [Entra ID is not available for it](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/codex), so this lesson does not cover it

Microsoft, Azure and Microsoft Foundry are trademarks of the Microsoft group of companies. This lesson is not affiliated with or endorsed by Microsoft or Anthropic.

## Next lesson

[08 · The Image](../08-the-image/)
