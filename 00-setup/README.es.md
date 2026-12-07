# 00 · Preparación del curso

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 00: Preparación del curso. Instalar las herramientas y correr la app de ejemplo." width="100%">
</p>

¡Bienvenido! En esta lección preparás tu máquina y vemos cómo funciona el curso. Lleva unos 15 minutos.

> **¿Tenés solo 5 minutos?** Si ya tenés Docker y `sbx` instalados, corré los tres comandos de la [sección 4](#4-verificá-que-todo-anda) y después el [script de cinco minutos](../README.es.md#miralo-en-cinco-minutos) del README. Ya estás para la lección 01.

## Cómo funciona el curso

<p align="center">
  <img src="../images/course-map.es.svg" alt="El mapa del curso: doce lecciones en orden, con el color de su pilar y lo que necesita cada una: 00 Preparación, 01 Los agentes actúan, 02 Tu primer sandbox, 03 Un agente trabajando, 04 Revisar lo que hizo, 05 Sandboxes con tu editor, 06 Cloud Sandboxes, 07 Tu modelo en Azure, 08 La imagen, 09 Modelos locales, 10 Herramientas con MCP, 11 Tu contrato de confianza." width="100%">
</p>

- Cada lección está en su propia carpeta (`00-setup`, `01-agents-act`, ...).
- Las lecciones arrancan con **conceptos** y siguen con una parte **práctica** con comandos para copiar y pegar.
- El código de cada lección está en su carpeta `code/`. La app compartida está en [`sample-app/`](../sample-app/).
- Cada lección termina con un **desafío** y un **quiz** corto.

## 1. Bajá el código

```bash
git clone https://github.com/ppiova/docker-ai-for-beginners.git
cd docker-ai-for-beginners
```

> Hacé un fork primero si querés subir las soluciones de los desafíos a tu propia cuenta de GitHub.

## 2. Instalá las herramientas

Según el módulo vas a necesitar distintas herramientas. Instalá lo que necesites ahora o volvé después.

| Herramienta | Para qué | Instalación |
|---|---|---|
| **Docker Desktop** (o Docker Engine en Linux) | Lecciones 01, 02, 08, 10 y 11, y la app de ejemplo | [docs.docker.com/get-docker](https://docs.docker.com/get-docker/) |
| **CLI `sbx`** (Docker Sandboxes) | Lecciones 02 a 07 y 09 a 11 | Ver abajo |
| **Git** | Todo | [git-scm.com](https://git-scm.com/) |
| **Python 3** (opcional) | Calculadora de costos de la lección 06 | [python.org](https://www.python.org/downloads/) |
| **Un editor** | Todo. La lección 05 cubre Zed y VS Code | [zed.dev](https://zed.dev/) · [code.visualstudio.com](https://code.visualstudio.com/) |

### Instalar `sbx` (Docker Sandboxes)

**No** necesitás Docker Desktop para usar `sbx`. Los sandboxes locales necesitan virtualización por hardware; los de la nube no.

**macOS** (Sonoma 14+, Apple silicon):

```bash
brew trust docker/tap
brew install docker/tap/sbx
```

**Windows 11** (64-bit Intel/AMD). Primero habilitá Windows Hypervisor Platform desde un PowerShell **como administrador**, después instalá:

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -All
winget install -h Docker.sbx
```

```text
Found Docker Sandboxes [Docker.sbx] Version 0.55.0
...
Successfully verified installer hash
Starting package install...
Successfully installed
```

Eso es `winget` en nuestra máquina (el segundo comando). Después abrí una terminal **nueva**: las que ya estaban abiertas todavía no encuentran `sbx`.

En las dos máquinas con Windows 11 donde corrimos el curso, Windows informaba la Hypervisor Platform como deshabilitada y los sandboxes locales funcionaron igual. Si tenés dudas con la tuya, preguntale a `sbx`: bajo `PLATFORM`, `sbx diagnose` tiene que mostrar `Virtualization` como soportada.

**Ubuntu 24.04+** (x86_64 o arm64). Verificá KVM, agregá tu usuario al grupo `kvm` e instalá:

```bash
lsmod | grep kvm
sudo usermod -aG kvm $USER
newgrp kvm
curl -fsSL https://get.docker.com | sudo REPO_ONLY=1 sh
sudo apt install docker-sbx
```

Las lecciones apuntan a **`sbx` 0.55 o posterior**, la versión de las últimas corridas. Si actualizaste desde una versión anterior, volvé a correr `sbx setup ssh`.

> Windows: los labs usan sintaxis de bash. Usá Git Bash para los comandos de varias líneas, o escribilos en una sola línea en PowerShell. El script de la lección 02 también viene en `.ps1`.

Después iniciá sesión con tu cuenta de Docker (se abre el navegador):

```bash
sbx login
```

```text
  Your one-time device confirmation code is: XXXX-XXXX
  Complete sign-in in your browser, then return to this terminal.
  Open this URL to sign in: https://login.docker.com/activate?user_code=XXXX-XXXX

  Waiting for authentication...
  Signed in as <your-docker-id>.
```

El código y el nombre son los tuyos; reemplazamos los nuestros.

> ¿Estás dentro de una VM? Los sandboxes locales necesitan **virtualización anidada**. Si no podés habilitarla, igual podés hacer las lecciones 01 y 08, y la 06 (Cloud Sandboxes).

## 3. Cuentas y API keys

| Qué | Para qué | Notas |
|---|---|---|
| **Cuenta de Docker** (gratis) | Todo | [hub.docker.com/signup](https://hub.docker.com/signup) |
| **Un proveedor de modelos para tu agente** | Lecciones 03–06 | Usá **Claude Code, Codex, OpenCode** u otro agente soportado. Ver [agentes soportados](https://docs.docker.com/ai/sandboxes/agents/) |
| **Docker Agentic Platform** (pago por uso) | Solo lección 06 (opcional) | Las altas nuevas hasta el **31 de enero de 2027** reciben USD 250 de crédito de cómputo. **Piden tarjeta de crédito** y cobran lo que exceda el crédito: [condiciones](https://www.docker.com/c/sbx-promo/) |

> **Nunca pegues API keys en archivos de este repo.** En la lección 03 las vas a guardar con `sbx secret set`, así los agentes nunca ven el valor real.

## 4. Verificá que todo anda

> Las salidas de esta sección se capturaron en Windows 11 con Docker Desktop 4.78 y `sbx` 0.55.0, el 1 y 2 de diciembre de 2026. Tus versiones van a ser otras.

```bash
docker version
docker compose version
sbx version
```

```text
Client:
 Version:           29.5.3
...
Server: Docker Desktop 4.78.0 (229452)
 Engine:
  Version:          29.5.3
...
Docker Compose version v5.1.4
sbx version v0.55.0 4e3a1998da25c1634f14e4c6ddc6ccefc9904449 (build 46438929366.1)
```

Después levantá la app de ejemplo:

```bash
cd sample-app
docker compose up --build
```

```text
...
 Container sample-app-api-1 Started 
api-1  | INFO:     Started server process [1]
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

`0.0.0.0` es la dirección dentro del contenedor. En tu máquina la API solo escucha en `127.0.0.1`.

Abrí <http://localhost:8000/docs>. Tenés que ver la API del **HelpDesk Assistant**:

![La página de la API del HelpDesk Assistant, con los endpoints GET / y GET /ask](images/api-docs.png)

`Ctrl+C` en la terminal para frenarla.

Corré los tests en un contenedor:

```bash
docker compose run --rm tests
```

```text
...
....                                                                     [100%]
4 passed in 0.54s
```

## Listo

| Si querés... | Andá a |
|---|---|
| Ver qué protege y qué no un contenedor (sin API key) | [01 · Los agentes actúan](../01-agents-act/README.es.md) |
| Ir directo a los sandboxes | [02 · Tu primer sandbox](../02-first-sandbox/README.es.md) |
