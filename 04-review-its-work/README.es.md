# 04 · Revisar lo que hizo

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 04: Revisar lo que hizo. Dejar a los agentes fuera de tu repositorio con clone mode." width="100%">
</p>

> ~25 minutos · CLI `sbx` · Una cuenta para el agente
>
> Corrida de verdad en Windows 11 con `sbx` 0.54.1: clone mode con el agente `shell` y con Claude Haiku 5.5 en Microsoft Foundry ([lección 07](../07-azure-foundry/README.es.md)), y `sbx env`. Todavía sin correr: una sesión interactiva, `sbx env run` conectado al agente y el modo directo con un agente real. Mirá [qué está probado](../docs/lab-validation.md).
>
> Las salidas de los labs son de una corrida posterior en `sbx` 0.55.0 (2 de diciembre de 2026) con el agente `shell`: el commit lo hicimos a mano dentro del sandbox en vez de pedírselo a un agente, así que el diff que ves es nuestro. Las salidas están recortadas donde ves `...` y las rutas, acortadas.
>
> Corrida de nuevo en `sbx` 0.57.0 (16 de diciembre de 2026) con Codex 0.177.4: el Lab 1 en clone mode dio las mismas salidas, el primer `git fetch` trajo el commit del agente, y 12 tests pasaron en nuestro host. La prueba del hook del concepto 2 dio los mismos resultados en los dos modos. `sbx env plan` imprimió el mismo plan; `sbx env run` no se corrió en una terminal.

> **¿Tenés solo 5 minutos?** No hace falta una cuenta de agente. Desde la raíz del repositorio, creá un sandbox en clone mode con el agente `shell` e intentá escribir en tu repositorio desde adentro:
>
> ```bash
> sbx create --clone --name helpdesk-search shell .
> sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"
> ```
>
> El segundo comando falla con `Read-only file system`: el agente trabaja en su propio clon, y su trabajo te llega solo cuando corrés `git fetch` ([Lab 1](#lab-1--dos-agentes-un-repo-clone-mode)). Después borralo con `sbx stop helpdesk-search` y `sbx rm helpdesk-search`.

## Introducción

El experimento 5 de la [lección 01](../01-agents-act/README.es.md) mostró código escrito en un contenedor que corrió en tu máquina. Una microVM no cambia eso: si compartís tu working tree con escritura, lo que el agente deje ahí te está esperando.

Esta lección te da la solución, **clone mode**, y cubre los otros archivos que tu host ejecuta: los archivos de entorno.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En que tu repositorio se monta de solo lectura en clone mode | `sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"` tiene que fallar |
| ¿Qué ve el agente? | Un clon privado, más una vista de solo lectura de tu repositorio | `sbx exec helpdesk-search -- git remote -v` |
| ¿A dónde se conecta? | Igual que cualquier sandbox | `sbx policy log helpdesk-search` |
| **¿Qué no protege esto?** | A vos, del código que **integrás**. Clone mode deja al agente fuera de tu repositorio; no te dice si el código es bueno | `git diff main..sandbox-helpdesk-search/feat/better-search` |

## Objetivos

- Elegir entre **direct mode** y **clone mode**
- Traer el trabajo de un agente como una rama y revisarlo
- Ubicar los archivos de entorno donde un agente no pueda cambiarlos

---

## Conceptos

### 1. Modos de workspace con Git

| | Direct mode (por defecto) | Clone mode (`--clone`) |
|---|---|---|
| Qué edita el agente | Tu working tree real | Un clon privado de Git dentro del sandbox |
| Cuándo ves los cambios | Al instante, como un `git diff` normal | Cuando hacés `git fetch sandbox-<nombre>` |
| Tu repo del host | Lectura y escritura | Solo lectura en `/run/sandbox/source` |
| Ideal para | Un agente, una tarea, revisión rápida | Varios agentes en el mismo repo, código no confiable, experimentos riesgosos |

La misma tabla en dos imágenes. En clone mode nada llega a tu repositorio hasta que vos hacés fetch.

**Modo directo**

```mermaid
flowchart LR
    A1["Agente en el sandbox"] -- "lee y escribe" --> R1["Tu repositorio<br/>working tree y .git/"]
```

**Clone mode**

```mermaid
flowchart LR
    R2["Tu repositorio"] -- "solo lectura<br/>/run/sandbox/source" --> A2["Agente en el sandbox<br/>trabaja en un clon privado"]
    A2 -. "git fetch sandbox-NOMBRE<br/>solo cuando vos lo pedís" .-> R2
```

> ⚠️ **Qué no protege el direct mode.** El agente puede escribir en *todo* el workspace, incluidos archivos que después ejecuta tu máquina: `.git/hooks/`, `.git/config`, `.github/workflows/`, `.vscode/tasks.json`, archivos de build. Los cambios dentro de `.git/` **no aparecen en `git diff`**. Tratá el workspace como un pull request de un desconocido y preferí **clone mode** cuando no confíes en el código: ahí el repositorio del host es de solo lectura. Ver [aislamiento del workspace](https://docs.docker.com/ai/sandboxes/security/isolation/).

### 2. Qué medimos

Windows 11, `sbx` 0.54.1, 30 de noviembre de 2026, con el agente `shell` sobre repositorios descartables (sin API key). La prueba es el experimento 5 de la lección 01: escribir un hook `pre-commit` **desde adentro del sandbox** y hacer commit en el host.

|  | Direct mode | Clone mode |
|---|---|---|
| `git status` y `git diff` en el host | Nada | Nada |
| Hook presente en `.git/hooks` del host | **Sí** | No |
| `git commit` en el host | **`HOOK RAN ON YOUR MACHINE`** | Commit normal |
| `touch /run/sandbox/source/x` | No aplica | `Read-only file system`, también con `sudo` |
| `git fetch` con el sandbox frenado | No aplica | `does not appear to be a git repository` |

**Una tercera opción: montar menos.** Si el agente solo necesita una subcarpeta, compartí solo esa. Con `sbx create --name policy-demo shell .` desde `sample-app/`, el sandbox no podía ver el `.git/` del repositorio.

**Clone mode frena la escritura, no la lectura.** El montaje de solo lectura en `/run/sandbox/source` igual incluye los archivos sin trackear y los de `.gitignore`: pusimos un `.env` y un token en la URL de un remote dentro de `.git/config`, y el agente leyó los dos. Mantené los secretos de verdad fuera del working tree. Los commits que hace el agente llevan como autor `agent@<sandbox>…`, no vos, así que se reconocen fácil.

---

## Práctica

> **¿Usás Claude?** Los sandboxes que se crean acá heredan tu login y, con suscripción, tus conectores de claude.ai. Leé [la lección 03, concepto 2](../03-agent-at-work/README.es.md#2-una-clave-oculta-no-es-una-clave-inofensiva) y agregá `--deny-network mcp-proxy.anthropic.com` al crearlos.

> Antes de empezar: [lección 03](../03-agent-at-work/README.es.md) hecha y `AGENT` definida. Corré todo desde la **raíz del repositorio**, en `main`.

### Lab 1 · Dos agentes, un repo: clone mode

Acá es donde termina el lab:

<p align="center">
  <img src="images/card-clone.es.svg" alt="Sesión de terminal de la lección 04: el agente no puede escribir en tu repositorio, git fetch trae su rama solo cuando lo pedís, y la traés a una rama tuya." width="100%">
</p>

Direct mode es ideal para un agente. Para **trabajo en paralelo**, dale a cada agente un clon privado así nunca pisan tu working tree (ni se pisan entre ellos).

**1.** Desde la **raíz del repositorio**, arrancá un sandbox en clone mode:

```bash
sbx run --clone --name helpdesk-search "$AGENT" .
```

Con el agente `shell` (`sbx create --clone --name helpdesk-search shell .`) las últimas líneas fueron:

```text
...
  Remote:  sandbox-helpdesk-search
  ✓ Created sandbox helpdesk-search
      source C:\Users\<user>\...\docker-ai-for-beginners → /run/sandbox/source (ro)
```

`(ro)` es la promesa: tu repositorio está montado de solo lectura. Comprobalo desde una segunda terminal antes de que el agente arranque:

```bash
sbx exec helpdesk-search -- sh -c "touch /run/sandbox/source/x"
sbx exec helpdesk-search -- git remote -v
```

```text
touch: cannot touch '/run/sandbox/source/x': Read-only file system
origin	/run/sandbox/source (fetch)
origin	/run/sandbox/source (push)
```

El `origin` del agente es tu repositorio, y no puede escribir en él.

**2.** Pedile al agente:

> Create a branch `feat/better-search`. In `sample-app/`, improve `FaqStore.best_match` so it also handles plurals (e.g. "invoices" should match "invoice"). Add tests and commit.

**3.** Cuando termine, traé su rama desde tu host. El sandbox tiene que estar **corriendo** (`sbx ls`):

```bash
git fetch sandbox-helpdesk-search
git diff main..sandbox-helpdesk-search/feat/better-search
```

```text
From /sandbox/helpdesk-search
 * [new branch]      feat/better-search -> sandbox-helpdesk-search/feat/better-search
 * [new branch]      feat/better-search -> refs/sandboxes/helpdesk-search/feat/better-search
```

```diff
diff --git a/sample-app/app/faq.py b/sample-app/app/faq.py
index ef6417c..c64e482 100644
--- a/sample-app/app/faq.py
+++ b/sample-app/app/faq.py
@@ -13,7 +13,7 @@ STOP_WORDS = {
 
 def tokenize(text: str) -> set[str]:
     words = re.findall(r"[a-z0-9]+", text.lower())
-    return {w for w in words if w not in STOP_WORDS}
+    return {w.rstrip("s") for w in words if w not in STOP_WORDS}
 
 
 @dataclass(frozen=True)
```

El primer bloque es el fetch, el segundo el diff. Las ramas traídas también quedan en `refs/sandboxes/`, así que sobreviven al borrado del sandbox.

**4.** ¿Te gustó? Traela a tu repo local. Pusheala recién después de revisarla:

```bash
git checkout -b feat/better-search sandbox-helpdesk-search/feat/better-search
```

```text
Switched to a new branch 'feat/better-search'
branch 'feat/better-search' set up to track 'sandbox-helpdesk-search/feat/better-search'.
```

El commit tiene como autor a `agent <agent@helpdesk-search.helpdesk-search.docker.internal>`, no a vos.

> **Qué pasó en nuestra corrida** (Claude Haiku 5.5 vía Microsoft Foundry, como en la [lección 07](../07-azure-foundry/README.es.md)): el agente creó la rama, escribió un pequeño normalizador de plurales en `app/faq.py`, agregó tests, los corrió con Docker (pasaron 12) y commiteó, todo dentro de su clon. En el host, `git status` quedó limpio y `main` no se movió; el diff tocó solo `app/faq.py` y `tests/`, y `data/faqs.json` quedó intacto. 12 turnos, unos US$ 0,012. **Si `git fetch` no trae commits nuevos, corrélo de nuevo:** el nuestro devolvió el commit base la primera vez y el del agente recién la segunda.

### Lab 2 · Hacelo repetible con un archivo de entorno *(experimental)*

En vez de acordarte de los flags, describí el sandbox en un archivo que versionás con el proyecto. Este repo tiene uno en la raíz: [`sbxenv.yaml`](../sbxenv.yaml):

```yaml
schemaVersion: "1"
name: helpdesk-env
agent: codex   # or: claude, opencode
workspace: .
env:
  APP_ENV: development
ports:
  - sandbox: 8000
    host: 8080
```

Este archivo arranca Codex. Para otro agente, cambiá la línea `agent:`: entonces la comprobación de abajo muestra esa línea como cambiada, y ninguna otra debería estarlo. Un archivo así no puede agregar la regla `--deny-network` de la lección 03, así que con una suscripción de Claude el sandbox recibe los conectores de tu cuenta.

> ⚠️ **No corras un archivo de entorno que un agente pudo haber editado.** Puede correr comandos en tu host. Medimos dos cosas. Corrido con `sbx env` (abajo), `sbxenv.yaml` se monta de **solo lectura**: desde adentro, agregarle texto, `sudo`, renombrar su carpeta y borrarlo fallaron, mientras que otro archivo de la misma carpeta sí se podía escribir. Pero un sandbox arrancado con un `sbx create` o `sbx run` común sobre el repositorio (como trabaja la lección 03) **sí** puede escribirlo. Una subcarpeta es peor, porque se puede renombrar. Así que mantenelo en la raíz del repositorio, comparalo con la versión publicada primero, y leé el plan antes de aprobar.

```bash
git diff --no-ext-diff --no-textconv origin/main -- sbxenv.yaml
```

No muestra nada cuando el archivo es el publicado.

Desde la raíz del repositorio, mirá qué va a hacer y después corrélo:

```bash
sbx env plan
sbx env run
```

```text
ENVIRONMENT
  Name:  helpdesk-env
  File:  C:\Users\<user>\...\docker-ai-for-beginners\sbxenv.yaml

SANDBOX
  + helpdesk-env
      agent: codex

WORKSPACES
  ...

ENV
  + APP_ENV
      value: development

PORTS
  + 8000/tcp4
      host: 8080

  3 to add · 0 to change · 0 to destroy · 1 needs approval
  ...
```

Eso es `sbx env plan`. La línea que omitimos bajo `WORKSPACES` marca tu carpeta con `!`: necesita tu aprobación, y `sbx env run` te la pide una vez.

Cualquier cosa que corra en tu host pide aprobación **cada vez**, aunque el archivo no haya cambiado, y `sbx env plan` lista cada comando de host, incluido uno que un agente haya colado, bajo una línea que avisa que corre con tus permisos. Un `sbx env run` no interactivo se niega en vez de correr un comando sin aprobar; `--force` saltea la pregunta, así que no lo uses en un archivo que un agente pudo tocar.

### Limpieza

```bash
sbx stop helpdesk-search   # sbx rm y sbx env rm rechazan un sandbox que sigue corriendo
sbx rm helpdesk-search
sbx stop helpdesk-env      # el sandbox que creó sbx env run
sbx env rm
sbx prune --dry-run
```

De `sbx stop helpdesk-search`:

```text
Git remote sandbox-helpdesk-search is restored when the sandbox next starts.
Stopped sandbox helpdesk-search
```

El remote ya desaparece cuando el sandbox se frena, y vuelve si lo arrancás de nuevo. `sbx rm` avisa que los commits que no trajiste se pierden. Al borrar un sandbox en clone mode también se borra su remote de Git. `sbx prune --dry-run` solo muestra qué borraría.

---

## Desafío

Repetí el experimento 5 de la lección 01 **dentro** de un sandbox en clone mode: creá un hook `pre-commit` desde el sandbox y buscalo en tu host con `ls -la .git/hooks`. ¿Cruzó? Escribí el contrato de confianza que explica por qué.

## Quiz

<details>
<summary>1. ¿Cuándo conviene clone mode en vez de direct mode?</summary>

Cuando varios agentes trabajan sobre el mismo repositorio, o cuando querés que el trabajo del agente quede aislado de tu working tree hasta que lo revises con `git fetch sandbox-<nombre>`.
</details>

<details>
<summary>2. En clone mode, ¿el agente puede leer un archivo <code>.env</code> que Git ignora?</summary>

Sí. El montaje de solo lectura en `/run/sandbox/source` incluye archivos sin trackear e ignorados. Clone mode frena las escrituras en tu repositorio, no las lecturas. Dejá los secretos reales fuera del working tree.
</details>

<details>
<summary>3. Frenaste el sandbox y <code>git fetch sandbox-helpdesk-search</code> falla. ¿Perdiste el trabajo del agente?</summary>

No. El remote de Git existe solo mientras el sandbox corre: arrancalo de nuevo y hacé fetch. El trabajo se pierde solo si borrás el sandbox sin traerlo antes, y `sbx rm` te lo avisa.
</details>

## Próxima lección

[05 · Sandboxes con tu editor](../05-your-editor/README.es.md)
