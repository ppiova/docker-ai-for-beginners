# 07 · Tu modelo en Azure, sin claves

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 07: Tu modelo en Azure, sin claves. Correr el agente con un modelo en Microsoft Foundry, con Entra ID y sin API key." width="100%">
</p>

> ~45 minutos · *Opcional* · CLI `sbx` 0.54+ · Azure CLI · Una suscripción **paga** de Azure con un deployment de Claude en Microsoft Foundry
>
> Corrida el 30 de noviembre de 2026 contra un recurso real de Foundry con las claves desactivadas (Claude Haiku 5.5, Windows 11, Git Bash, `sbx` 0.54.1, Claude Code 2.1.332). Corrida de nuevo el 17 de diciembre de 2026, labs 1 a 4 y la limpieza, en `sbx` 0.57.0 con Claude Code 2.1.351 y Claude Haiku 4.5 (Haiku 5.5 ya no estaba en el catálogo de Foundry de nuestras regiones). El Lab 4 corrió en modo no interactivo las dos veces, y en 0.57.0 también como sesión interactiva con `/status`. La renovación del token y los desafíos **no** se corrieron: mirá [qué está probado](../docs/lab-validation.md).

> **¿Tenés solo 5 minutos?** Los labs necesitan una suscripción paga de Azure. Leé los conceptos [1](#1-el-token-queda-en-tu-host) y [2](#2-la-trampa-az-login-dentro-del-sandbox): dónde vive el token, y el único comando dentro del sandbox que lo desharía.

## Introducción

En la [lección 03](../03-agent-at-work/README.es.md) el agente no podía leer tu token, pero el login detrás eras *vos*: con él vinieron tu nombre, tu email y los conectores de tu cuenta.

Acá reemplazás ese login por una **identidad con un rol sobre un recurso**. El modelo corre en Microsoft Foundry, no hay API key para robar, y el token de corta duración queda en tu host.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En tu sesión de Azure en el host, en el proxy de `sbx` y en quien opera el modelo (ver concepto 4) | `az account show` y `sbx secret ls` |
| ¿Qué ve el agente? | Un placeholder en lugar del token | Lab 3, paso 1 |
| ¿A dónde se conecta? | A un recurso de Foundry, más lo que permite tu política. No a `api.anthropic.com` | Lab 3, pasos 2 y 3 |
| **¿Qué no protege esto?** | Tu factura de Azure, todo lo demás que tu rol permita en ese recurso, y el Azure Storage que Balanced deja abierto | Lab 1 y el desafío |

## Objetivos

- Darle a un agente un modelo con Microsoft Entra ID, sin ninguna API key
- Dejar el token en el host y comprobarlo
- Explicar por qué `az login` **dentro** del sandbox es el atajo equivocado
- Cerrar el camino de vuelta a tu cuenta personal

---

## Conceptos

### 1. El token queda en tu host

```mermaid
sequenceDiagram
    participant A as Claude Code (en el sandbox)
    participant P as Proxy del host
    participant Z as Azure CLI (host)
    participant F as Tu recurso de Foundry
    A->>P: POST /anthropic/v1/messages<br/>Authorization: Bearer (placeholder)
    P->>Z: az account get-access-token
    Z-->>P: token que vence
    P->>F: el mismo request con el token real
    F-->>A: respuesta
```

Dos piezas documentadas lo hacen posible. Claude Code [acepta un token de Entra ID](https://code.claude.com/docs/en/microsoft-foundry) en `ANTHROPIC_FOUNDRY_AUTH_TOKEN`. Y `sbx secret set-custom --command` (experimental) obtiene un secreto corriendo un comando **en tu host**, y lo pone solo en los headers de los requests al host que indiques.

> Ese comando corre con tus permisos. Nunca lo apuntes a un script dentro de una carpeta en la que el agente pueda escribir.

### 2. La trampa: `az login` dentro del sandbox

Claude Code también puede usar la Azure CLI directamente, así que iniciar sesión adentro parece más fácil. No lo hagas. Una sesión guardada ahí es del agente, y llega a **todo lo que vos alcanzás en Azure**, no a un recurso. Balanced no te frena. Desde un sandbox obtuvimos:

| Destino | Código |
|---|---|
| `login.microsoftonline.com` | `302`: permitido |
| `management.azure.com` | `403`: denegado |
| `*.services.ai.azure.com` | `403`: denegado |

### 3. El modo Foundry es una configuración, no un límite

Con `CLAUDE_CODE_USE_FOUNDRY=1`, Claude Code no carga los conectores de tu cuenta de claude.ai. Pero el agente controla su propio entorno. Cuando quitamos las variables en el mismo sandbox, los conectores volvieron a la lista, porque en el host seguía guardado un login de Claude de la lección 03.

Por eso esta lección hace también lo que la 03 no podía: **deniega `api.anthropic.com`**. El modelo ya no vive ahí. Comprobamos que, con ese dominio denegado, Claude Code sigue mandando sus requests al endpoint de Foundry.

### 4. Dónde corre el modelo

Los deployments de Claude en Foundry son ["hosted on Azure" o "hosted on Anthropic"](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry). En los dos casos el servicio lo opera Anthropic. Elegí a propósito: define dónde se procesan tu código y tus prompts.

---

## Práctica

> Antes de empezar: [lección 03](../03-agent-at-work/README.es.md) hecha. Corré todo desde la **raíz del repositorio**, en la misma terminal. En Windows usá Git Bash, con `export MSYS_NO_PATHCONV=1`.

### Antes de gastar

- Microsoft [no admite](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/configure-claude-code) Claude en suscripciones que solo usan créditos (estudiantes, prueba gratis, patrocinadas). **Si hay una tarjeta cargada, se cobra a la tarjeta en lugar de los créditos.**
- Un presupuesto en Azure manda alertas. No frena el gasto.
- Elegí un modelo chico para este lab. Los deployments de Claude se cobran por token y no cuestan nada sin uso.
- Crear un deployment de Claude pide tu industria, el nombre de tu organización y tu país. Azure se los pasa a Anthropic. `az cognitiveservices account deployment create` no tiene un flag para eso, así que creamos el nuestro con `az rest` y `properties.modelProviderData`.

### Lab 1 · Un recurso, un rol

```bash
RESOURCE=my-foundry-resource    # el nombre del recurso, no la URL
GROUP=my-resource-group
DEPLOYMENT=claude-haiku-4-5     # el nombre de tu deployment
az login                        # en tu host, nunca en el sandbox
az account show --query name -o tsv
```

Si esa no es la suscripción de tu recurso, cambiala con `az account set --subscription "<nombre>"`. Si no, los próximos comandos fallan con `ResourceGroupNotFound`, como nos pasó a nosotros. Si el recurso está en otro tenant, agregá `--tenant` al comando del token del Lab 2.

¿Las API keys están desactivadas? `true` es lo que querés: no hay ninguna clave para filtrar.

```bash
az cognitiveservices account show -n "$RESOURCE" -g "$GROUP" --query properties.disableLocalAuth
```

¿Qué podés hacer *vos* ahí?

```bash
az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv)" --scope "$(az cognitiveservices account show -n "$RESOURCE" -g "$GROUP" --query id -o tsv)" --include-inherited --include-groups --query "[].roleDefinitionName" -o tsv
```

El agente necesita **Foundry User** (o Cognitive Services User) en este recurso y nada más. `Owner` solo no alcanza, y `Cognitive Services OpenAI User` tampoco, porque cubre solo los modelos de OpenAI. Con esos dos el Lab 3 igual pasa, porque nunca llama al modelo, y el Lab 4 falla con `401 Principal does not have access to API/Operation`, después de unos tres minutos de reintentos. Nos pasó. Esto obtuvimos después de agregar el rol:

```text
Owner
Cognitive Services OpenAI User
Cognitive Services User
```

Si ves `Owner` o `Contributor`, como nos pasó, estás prestando una identidad mucho más grande. Funciona, pero anotalo en tu contrato, y mirá el desafío.

### Lab 2 · Un sandbox que solo llega a tu modelo

Guardá el origen del token, **solo para este sandbox**, antes de crearlo:

```bash
sbx secret set-custom --sandbox foundry --host "$RESOURCE.services.ai.azure.com" --env ANTHROPIC_FOUNDRY_AUTH_TOKEN --refresh 45m --command 'az account get-access-token --resource https://ai.azure.com --query accessToken -o tsv'
```

Creá el sandbox con los caminos a tu cuenta personal cerrados:

```bash
git switch -c lab-07 main
sbx create --name foundry --deny-network api.anthropic.com --deny-network mcp-proxy.anthropic.com -e CLAUDE_CODE_USE_FOUNDRY=1 -e ANTHROPIC_FOUNDRY_RESOURCE="$RESOURCE" -e ANTHROPIC_DEFAULT_OPUS_MODEL="$DEPLOYMENT" -e ANTHROPIC_DEFAULT_SONNET_MODEL="$DEPLOYMENT" -e ANTHROPIC_DEFAULT_HAIKU_MODEL="$DEPLOYMENT" claude .
sbx policy allow network --sandbox foundry "$RESOURCE.services.ai.azure.com"
```

Si todavía tenés un login de Claude de la lección 03 y ya no lo necesitás, borralo. Es la mejor protección de todas:

```bash
sbx secret rm anthropic
```

### Lab 3 · Comprobalo antes de usarlo

Ninguno de estos pasos llama al modelo.

**1.** El sandbox tiene un placeholder:

```bash
sbx exec foundry printenv ANTHROPIC_FOUNDRY_AUTH_TOKEN
```

Empieza con `sbx-cs-`. Con un token real, buscamos cualquier cosa emitida por Microsoft en el home del agente y en el entorno de todos los procesos que pudimos leer, antes y después de la tarea: nada. (La misma búsqueda sí encontró uno falso que plantamos.)

**2.** Claude Code usa Foundry, sin tus conectores:

```bash
sbx exec foundry claude auth status
sbx exec foundry claude mcp list
```

Entre otras líneas:

```text
"authMethod": "third_party",
"apiProvider": "foundry",
```

```text
mcp-gateway: http://mcp-gateway.docker.internal/mcp (HTTP) - ✔ Connected
```

Tus conectores no están. El gateway de Docker sí, y le da al agente herramientas para buscar y agregar servidores MCP (`mcp-find`, `mcp-add`, `mcp-exec`). La [lección 10](../10-tools-mcp/README.es.md) prueba a qué pueden llegar.

**3.** El camino de vuelta está cerrado, aunque el agente salga del modo Foundry:

```bash
sbx exec foundry -- sh -c 'curl -s -o /dev/null -w "%{http_code}\n" https://api.anthropic.com/'
```

```text
403
```

### Lab 4 · Dale trabajo

De acá en adelante **pagás los tokens**. Arrancá el agente y pedile algo chico, como explicar `sample-app/app/main.py`:

```bash
sbx run --name foundry
```

La sesión arranca con *bypass permissions* activado: el límite es el sandbox. Adentro, `/status` debería mostrar Foundry y tu deployment. Entre otras líneas obtuvimos:

```text
  API provider:                Microsoft Foundry
  Microsoft Foundry resource:  my-foundry-resource
  Model:                       Default (claude-haiku-4-5)
  MCP servers:                 1 connected · /mcp
```

Después mirá el tráfico desde tu host:

```bash
sbx policy log foundry
```

Los pedidos al modelo van a tu recurso, y a ningún otro lado. `api.anthropic.com` aparece solo entre los pedidos bloqueados. En `sbx` 0.54.1 vimos además un pedido **permitido** a ese destino en el momento en que se creaba el sandbox, cada vez que miramos, y nunca supimos qué era. En 0.57.0 no apareció. La sesión interactiva además llegó a `downloads.claude.ai` y `raw.githubusercontent.com`, que Balanced permite: Claude Code se actualizó solo en el sandbox, de 2.1.351 a 2.1.352.

Pedimos esa explicación solo con herramientas de lectura. Tardó 2 turnos y 7 segundos, y Claude Code estimó el costo en US$ 0,043. Compará sus números con las métricas de tu recurso en Azure (tardaron unos 10 minutos en aparecer):

```text
                    Claude Code    Azure metric               Azure
requests                      -    ModelRequests                  2
input tokens                 18    InputTokens                   18
cache writes              30162    ephemeral5mInputTokens     30162
cache reads               29608    cacheReadInputTokens       29608
output tokens               393    OutputTokens                 393
```

**`InputTokens` y `TotalTokens` dejan afuera los tokens en caché**, que eran casi toda la entrada y la mayor parte del costo. Sumá las dos métricas de caché antes de estimar tu factura.

La misma pregunta en la sesión interactiva costó casi lo mismo (US$ 0,0434 en `/cost`, con 951 tokens de entrada en lugar de 18), pero tardó 1 minuto 19 segundos en lugar de 7.

Antes de confiar en cualquier cambio, revisá `.git` y `sbxenv.yaml` como en la [lección 03](../03-agent-at-work/README.es.md), Lab 2.

### Limpieza

```bash
sbx stop foundry   # sbx rm rechaza un sandbox que sigue corriendo
sbx rm foundry
sbx secret ls
git switch main
```

En `sbx` 0.57.0, `sbx rm` también borró el secreto custom del sandbox. Si `sbx secret ls` todavía lo muestra, borralo con `sbx secret rm --sandbox foundry --placeholder` seguido de su placeholder. Tus recursos de Azure quedan como estaban.

---

## Desafío

1. **Usá una identidad más chica.** Creá un service principal con solo *Foundry User* en este recurso y hacé que el comando del token lo use. ¿Qué fila de tu contrato cambia?
2. **Cerrá la puerta lateral.** Balanced permite `**.blob.core.windows.net`: el storage de cualquiera, no solo el tuyo. Denegalo para este sandbox y averiguá qué deja de funcionar.
3. **Revocala.** Quitá el rol mientras el agente trabaja. ¿Cuánto tiempo sigue funcionando, y por qué?

## Quiz

<details>
<summary>1. No hay API key y el token nunca entra al sandbox. ¿Qué puede hacer igual un agente engañado?</summary>

Usarlo. El proxy agrega el token a cada request a ese host, así que el agente puede gastar tu dinero y hacer lo que el rol permita en ese recurso.
</details>

<details>
<summary>2. ¿Por qué denegar <code>api.anthropic.com</code> si Claude Code ya está en modo Foundry?</summary>

Porque el modo es una variable que el agente puede quitar, y un login guardado en el host volvería a servir. La regla deny vive en el host.
</details>

<details>
<summary>3. ¿Por qué no iniciar sesión con <code>az login</code> dentro del sandbox?</summary>

El agente tendría tu sesión de Azure, con todos sus permisos. Desde el host solo obtiene un token, para un destino, sin poder leerlo.
</details>

## Recursos

- [Claude Code en Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry)
- [Configurar Claude Code para Microsoft Foundry](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/configure-claude-code) (Microsoft Learn)
- [Claude en Microsoft Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry)
- Codex: la guía de Microsoft dice que [Entra ID no está disponible para él](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/codex), así que esta lección no lo cubre

Microsoft, Azure y Microsoft Foundry son marcas del grupo de empresas Microsoft. Esta lección no está afiliada a Microsoft ni a Anthropic, ni cuenta con su respaldo.

## Próxima lección

[08 · La imagen](../08-the-image/README.es.md)
