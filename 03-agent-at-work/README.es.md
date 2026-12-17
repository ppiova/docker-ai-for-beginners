# 03 · Un agente trabajando

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 03: Un agente trabajando. Dejar que un agente trabaje con claves que no puede leer, y revisar antes de confiar." width="100%">
</p>

> ~30 minutos · CLI `sbx` · Una cuenta para el agente
>
> Corrida el 30 de noviembre de 2026 con **Claude Code** (Windows 11, `sbx` 0.54.1, Balanced), y el 6 de diciembre de 2026 con **Codex** 0.174.0 (`sbx` 0.55.0): la tarea, la revisión y el Lab 3. Codex 0.177.4 hizo las tres cosas de nuevo en `sbx` 0.57.0 (16 de diciembre de 2026), con los mismos resultados. OpenCode **no** se corrió: mirá [qué está probado](../docs/lab-validation.md). No se muestran salidas de pasos que nadie corrió.

> **¿Tenés solo 5 minutos?** Guardá la credencial de tu agente ([Lab 1](#lab-1--credenciales-para-tu-agente-de-forma-segura)) y hacé los pasos 1 y 2 del [Lab 2](#lab-2--dejá-que-un-agente-mejore-el-helpdesk-assistant): creá el sandbox y buscá tu clave adentro. Vas a encontrar un marcador, `proxy-managed`, no tu clave. Dale la tarea al agente cuando tengas los 30 minutos, o borrá el sandbox como en [Limpieza](#limpieza).

## Introducción

Un agente de código es más útil cuando trabaja solo: instala paquetes, corre tests, arregla lo que se rompió y vuelve a intentar. Aprobar cada comando le quita sentido. Trabajar sin aprobaciones suele llamarse *YOLO mode*; este curso lo llama **modo autónomo**.

Acá dejás que un agente mejore el [HelpDesk Assistant](../sample-app/) de forma autónoma, con credenciales que puede usar pero no leer, y revisás el resultado antes de que tu máquina confíe en algo.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En el proxy del host, con tus claves | `sbx secret ls` (los valores nunca se muestran) |
| ¿Qué ve el agente? | El repositorio, placeholders en lugar de claves, y **quién sos**: después de iniciar sesión en Claude, tu nombre, email y organización | Lab 2, paso 2 |
| ¿A dónde se conecta? | A su modelo, a lo que permite tu política y, con una suscripción de Claude, **a los conectores de tu cuenta de claude.ai**, salvo que los deniegues | Lab 2, paso 2, y `sbx policy log helpdesk` |
| **¿Qué no protege esto?** | Tu repositorio, incluidos `.git/` y `sbxenv.yaml`. Ni lo que el agente **hace** con una credencial, o con tu código, en un sitio permitido. Y un login guardado es **global**: cada sandbox nuevo de ese agente arranca con la sesión iniciada | Lab 2, paso 4, y `sbx secret ls` |

## Objetivos

- Elegir un agente y guardar su credencial sin que vea la clave
- Dejarlo trabajar de forma autónoma y observarlo desde tu host
- **Revisar antes de confiar**: mirar `.git` antes de correr Git
- Acceder a un servicio que corre dentro del sandbox

---

## Conceptos

### 1. Inyección de credenciales: el agente nunca ve tu key

```mermaid
sequenceDiagram
    participant A as Agente (en el sandbox)
    participant P as Proxy del host
    participant K as Keychain
    participant M as api.openai.com
    A->>P: POST /v1/responses<br/>Authorization: proxy-managed
    P->>P: ¿api.openai.com está permitido?
    P->>K: Buscar el secreto del servicio "openai"
    K-->>P: API key real
    P->>M: POST /v1/responses<br/>Authorization: Bearer sk-...
    M-->>A: respuesta
```

Dentro del sandbox la credencial es solo un **valor centinela**. Si un prompt injection convence al agente de imprimir o filtrar sus variables de entorno, no hay ninguna clave para robar.

### 2. Una clave oculta no es una clave inofensiva

El agente no puede leer tu credencial, pero **sí puede usarla**. Cuando iniciamos sesión con una suscripción de Claude, el sandbox recibió también los conectores de esa cuenta de claude.ai: entre ellos, correo, calendario y archivos. Un conector en `Connected` le permite a un agente autónomo leer o cambiar cosas **fuera** del sandbox, y pasa por los dominios del proveedor del modelo, que Balanced permite.

Dos cosas que esperábamos que lo limitaran no lo hicieron:

- Un sandbox **nuevo**, en el que nadie inició sesión, arrancó con el mismo login y los mismos conectores.
- Borrar el archivo de aprobación (`credentials.yaml`) no cambió eso.

Lo que funcionó es una regla en el host, que el agente no puede quitar: denegar `mcp-proxy.anthropic.com`. El Lab 2 empieza con ella.

---

## Práctica

> Antes de empezar: [lección 02](../02-first-sandbox/README.es.md) hecha. Corré todo desde la **raíz del repositorio**.

### Lab 1 · Credenciales para tu agente, de forma segura

Elegí un agente. La tarea la corrimos con Claude Code y con Codex. Con OpenCode todavía no se corrió:

```bash
AGENT=claude     # o: codex, opencode
```

En PowerShell: `$AGENT = "claude"`. Seguí en la misma terminal o definila de nuevo.

| Agente | Credencial |
|---|---|
| `codex` | `sbx secret set openai` (API key) o `sbx secret set openai --oauth` (inicio de sesión) |
| `claude` | `/login` dentro del sandbox (suscripción; leé la nota de abajo), o `sbx secret set anthropic` (API key, no la corrimos) |
| `opencode` | El secreto del proveedor que uses |

Mirá los [agentes soportados](https://docs.docker.com/ai/sandboxes/agents/) para cada uno. Por ejemplo, para Codex:

```bash
# Opción A: iniciar sesión con tu cuenta de OpenAI/ChatGPT (el OAuth corre en tu host)
sbx secret set openai --oauth

# Opción B: guardar una API key de OpenAI (te pide el valor)
sbx secret set openai
```

> **Los secretos son globales por defecto**: los puede usar cualquier sandbox. Agregale `--sandbox helpdesk` a una API key para limitarla a este. Los logins con `--oauth` siempre son globales.

<details>
<summary>Claude: <code>/login</code> termina con <i>HTTP 401</i></summary>

Nos pasó. El inicio de sesión está bien, pero `sbx` retiene el token porque le falta un **binding**: una aprobación que dice a dónde puede ir esa credencial. La señal es esta línea al crear el sandbox:

```text
Note: no binding authorizes anthropic — the credential was not injected.
```

`sbx` puede pedir la aprobación en una terminal, pero a nosotros no nos la pidió ni `sbx run` ni `sbx create` en la 0.54.1. (En la 0.57.0, `sbx create` con el kit `shell-credentials` sí la pidió, para una API key: mirá las notas de Aider en la [lección 05](../05-your-editor/README.es.md).) La [documentación de Docker](https://docs.docker.com/ai/sandboxes/configuration/credentials/) permite escribirla a mano, en `%APPDATA%\sbx\credentials.yaml` en Windows o `~/.config/sbx/credentials.yaml` en los demás:

```yaml
bindings:
  anthropic:
    oauth:
      domains: [platform.claude.com, api.anthropic.com]
```

No contiene ningún secreto. Leelo como lo que es: permiso para que tus sandboxes usen tu cuenta. Crealo, borrá y volvé a crear el sandbox, e iniciá sesión. La documentación no trae un ejemplo de OAuth; este es el que nos funcionó en 0.54.1.
</details>

Opcional: dejá que los agentes usen GitHub (para abrir PRs) reutilizando tu login de `gh`, que se resuelve en tu host cuando hace falta:

```bash
sbx secret set github --command 'gh auth token'
```

Revisá qué quedó guardado (los valores nunca se muestran):

```bash
sbx secret ls
```

### Lab 2 · Dejá que un agente mejore el HelpDesk Assistant

**1.** Volvé a la **raíz del repositorio** (así el agente también ve el historial de Git) y creá un sandbox con nombre, **con la regla ya puesta**:

```bash
git switch -c lab-03 main   # cada lección en su propia rama
sbx create --name helpdesk --deny-network mcp-proxy.anthropic.com "$AGENT" .
sbx run --name helpdesk
```

La primera vez descarga la imagen del agente. Las siguientes arranca en segundos. Con otros agentes la regla no molesta, pero tampoco los cubre: averiguá a qué se conecta tu cuenta.

**2.** Iniciá sesión si el agente lo pide y, **antes de darle ninguna tarea**, mirá qué vino con el login. Desde una segunda terminal (estos son para Claude):

Los tokens son marcadores:

```bash
sbx exec helpdesk -- sh -c 'grep -o "sk-ant-[a-z0-9-]*" ~/.claude/.credentials.json'
```

```text
sk-ant-oat01-proxy-managed
sk-ant-ort01-proxy-managed
```

Los conectores de tu cuenta no tienen acceso. Solo `mcp-gateway`, que es de Docker, puede decir `Connected`:

```bash
sbx exec helpdesk claude mcp list
```

```text
claude.ai <connector>: https://... - ! Needs authentication
mcp-gateway: http://mcp-gateway.docker.internal/mcp (HTTP) - ✔ Connected
```

Y estos son los **nombres** de los datos de tu cuenta que el agente puede leer. Después de iniciar sesión dentro del sandbox, los nuestros incluían `emailAddress`, `fullName` y `organizationName`:

```bash
sbx exec helpdesk -- sh -c 'jq -r ".oauthAccount // {} | keys | join(\" \")" ~/.claude.json'
```

> Lo que esto no cubre: la regla bloquea el camino que usa Claude Code para los conectores. No podés bloquear `api.anthropic.com`, porque ahí está el modelo, y no probamos qué más permite tu login ahí. La [lección 07](../07-azure-foundry/README.es.md) usa un modelo que vive en otro lado, así que ahí sí podés.

**Con Codex** el chequeo es un solo comando. La key es un marcador:

```bash
sbx exec helpdesk -- printenv OPENAI_API_KEY
```

```text
proxy-managed
```

El mismo marcador está en `~/.codex/auth.json`. En nuestras corridas (Codex 0.172.0 y 0.174.0 con una API key, `sbx` 0.55.0) el log de la política mostró a Codex llegando a `chatgpt.com` al arrancar, antes de su primera llamada a `api.openai.com`, y también a `github.com` y `ab.chatgpt.com`. No investigamos qué manda ahí. En `sbx` 0.57.0, Codex 0.177.4 llegó a los mismos cuatro hosts.

Ahora pasale al agente la tarea de [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Copiala y pegala en el agente. En resumen: agregar los endpoints `/health` y `/faqs`, escribir tests y **correr los tests con Docker dentro del sandbox**.

**3.** Mientras trabaja, abrí una **segunda terminal** en tu host:

```bash
sbx ls
```

**4.** Antes de correr **cualquier** comando de Git en tu host, buscá archivos que Git ejecutaría. Leelos directamente, porque hasta `git status` obedece a `.git/config`:

```bash
ls -la .git/hooks        # solo se esperan archivos *.sample
cat .git/config          # sin hooksPath, fsmonitor, filter ni alias que no hayas agregado vos
cat sbxenv.yaml          # sin comandos que no hayas agregado vos: la lección 04 corre este archivo
```

Después revisá los cambios:

```bash
git status
git diff
```

**5.** El agente construyó imágenes y corrió contenedores... pero no en tu máquina:

```bash
docker ps          # en tu host: nada del agente
sbx exec helpdesk docker ps -a    # dentro del sandbox: sus contenedores, si dejó alguno
sbx exec helpdesk docker images   # y las imágenes que construyó
```

> **Esta es la idea central de la lección.** El agente tuvo autonomía total (sudo, Docker, instalar paquetes), y los paquetes, imágenes y contenedores quedaron fuera de tu host. Los archivos de tu workspace sí cambiaron, por eso los revisaste en el paso 4.
>
> En nuestra corrida Claude Code agregó los dos endpoints y cuatro tests, pasaron 8 tests (los volvimos a correr nosotros), solo cambiaron tres archivos de `sample-app/`, y `docker build` no necesitó ningún certificado extra. Codex hizo lo mismo en 42 segundos: los dos endpoints, cuatro tests, dos archivos cambiados, y pasaron 8 de nuevo cuando los corrimos. Corrió los tests con `docker compose run --rm`, así que `docker ps -a` no mostró nada y `docker images` mostró la imagen. Tu agente puede hacerlo distinto.

<details>
<summary>Troubleshooting: <code>docker build</code> dentro del sandbox falla con <i>self-signed certificate in certificate chain</i></summary>

Los contenedores que levanta el Docker Engine del sandbox tienen **su propio trust store** y no heredan el CA del proxy del sandbox. Si `pip install` falla durante un build dentro del sandbox, la solución oficial es agregar el CA del proxy a la imagen de build. Pedile al agente que siga [Certificate errors during Docker builds](https://docs.docker.com/ai/sandboxes/troubleshooting/#certificate-errors-during-docker-builds), y dejá el `sbx-proxy-ca.crt` generado **fuera de Git**. Ya está en el [`.gitignore`](../.gitignore) del repo.
</details>

### Lab 3 · Accedé a la app que corre dentro del sandbox

Así termina el lab:

<p align="center">
  <img src="images/card-port.es.svg" alt="Sesión de terminal de la lección 03: se publica el puerto del sandbox, el host llega a la API en localhost 8080, el docker ps del host está vacío, y docker ps dentro del sandbox muestra el contenedor de la API." width="100%">
</p>

Los sandboxes están aislados de la red, así que tu navegador todavía no llega a la API. Pedile al agente que la levante:

> Start the API with `cd sample-app && API_BIND=0.0.0.0 docker compose up -d --build api` and confirm it answers on port 8000.

Después publicá el puerto del sandbox en tu host:

```bash
sbx port publish helpdesk 8080:8000
```

Si no responde enseguida, esperá unos segundos: puede que la API todavía esté arrancando.

Abrí <http://localhost:8080/docs>. Esa es la API corriendo en el daemon de Docker privado del sandbox. Cuando termines:

```bash
sbx port unpublish helpdesk 8080:8000
```

¿Te gustó el resultado? Guardalo en su rama y volvé a `main`, así los próximos labs arrancan limpios:

```bash
git add sample-app && git commit -m "Lesson 03: health and faqs endpoints"
git switch main
```

### Limpieza

```bash
sbx stop helpdesk   # pausar: conserva todo lo instalado
sbx rm helpdesk     # borrar el sandbox y todo lo que tiene adentro
```

**Borrar el sandbox no cierra tu sesión.** Mirá qué queda en tu host:

```bash
sbx secret ls
```

Una fila `(global)` significa que el próximo sandbox arranca con tu cuenta. Borrala cuando termines (con Claude, borrá también el archivo `credentials.yaml` si lo creaste):

```bash
sbx secret rm anthropic
sbx secret rm openai      # si la guardaste para Codex
```

---

## Desafío

**Cerralo todo.** Repetí el Lab 2 en una rama nueva (`git switch -c lab-03-locked main`), pero esta vez:

1. Creá el sandbox con reglas **deny** para PyPI, solo para ese sandbox:

   ```bash
   sbx run --name helpdesk-locked --deny-network mcp-proxy.anthropic.com --deny-network pypi.org --deny-network files.pythonhosted.org "$AGENT"
   ```
2. Pedile al agente que agregue una dependencia nueva (por ejemplo, `rapidfuzz` para búsqueda difusa).
3. Mirá qué pasa y encontrá los requests bloqueados con `sbx policy log`.
4. Decidí: ¿cuál es el conjunto *mínimo* de reglas que le permite al agente terminar la tarea? Sacá las reglas deny y reemplazalas por las reglas allow más acotadas que puedas.

Compartí tu set de reglas final en un [issue](https://github.com/ppiova/docker-ai-for-beginners/issues) o en redes con `#DockerSandboxes`.

## Quiz

<details>
<summary>1. ¿Dónde queda tu API key de OpenAI cuando corrés <code>sbx secret set openai</code>?</summary>

En el keychain del sistema operativo, en el **host**. El sandbox solo ve un valor centinela; el proxy del host pone la key real en los requests a los dominios del proveedor.
</details>

<details>
<summary>2. El agente corrió <code>docker compose up</code>. ¿Por qué no ves los contenedores en el <code>docker ps</code> de tu host?</summary>

Porque cada sandbox tiene **su propio daemon de Docker privado** dentro de la microVM. Usá `sbx exec <nombre> docker ps` para verlos.
</details>

<details>
<summary>3. El agente solo tiene un placeholder en lugar de tu token. ¿Tu cuenta está a salvo de él?</summary>

No puede robarte el token, pero puede actuar con él, porque el proxy pone el real en cada request permitido. Lo que lo limita es a dónde puede conectarse, a qué se conecta tu cuenta y lo que revisás.
</details>

## Próxima lección

[04 · Revisar lo que hizo](../04-review-its-work/README.es.md)
