# 02 · Tu primer sandbox

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 02: Tu primer sandbox. Mirar adentro de una microVM y controlar su red." width="100%">
</p>

> ~25 minutos · CLI `sbx` · Docker corriendo (paso 4) · Sin API key
>
> Corrida de verdad en Windows 11 con `sbx` 0.54.1 (30 de noviembre de 2026) de nuevo con 0.55.0 (2 de diciembre de 2026), y otra vez con 0.57.0 (16 de diciembre de 2026), con los mismos resultados. Las salidas son de la segunda corrida, con las dos líneas que cambian en 0.57.0 puestas al día, recortadas donde ves `...` y con rutas acortadas. Falta en macOS y Linux: mirá [qué está probado](../docs/lab-validation.md).

> **¿Tenés solo 5 minutos?** Desde la raíz del repositorio, corré `./02-first-sandbox/code/policy-lab.sh` (en PowerShell, `02-first-sandbox\code\policy-lab.ps1`). Hace el Lab 1 de una vez, sin IA adentro: el Docker propio del sandbox, un sitio bloqueado, una regla que lo permite, un deny que gana, lo que permite Balanced y el log de red. Después borra el sandbox. Necesita `sbx` y Docker corriendo; si nunca usaste `sbx`, corré antes `sbx policy init balanced`.

## Introducción

En la [lección 01](../01-agents-act/README.es.md) viste qué comparte un contenedor común con tu máquina. **Docker Sandboxes** le da a cada agente su propia **microVM**, con kernel, filesystem, daemon de Docker y red propios, y hace pasar cada conexión saliente por un proxy de políticas en tu host.

Vas a empezar con el agente `shell`, un sandbox sin IA adentro, para mirar el límite antes de confiarle algo.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En el límite de la microVM y el proxy del host | `sbx exec policy-demo -- uname -r` da otro kernel que en la lección 01 |
| ¿Qué ve el agente? | El workspace que montaste, no tu carpeta personal | `sbx exec policy-demo -- sh -c 'ls -la ~/.ssh'` (con comillas, si no tu propia shell expande `~`) |
| ¿A dónde se conecta? | Solo a donde permite tu política | `sbx policy log policy-demo` |
| **¿Qué no protege esto?** | Los archivos del workspace, y **tus datos en cualquier destino que la política permita**: Balanced permite Gist y almacenamiento en la nube. El reenvío del agente SSH, cuando tu host tiene uno corriendo, le permite **firmar** con tus claves | `sbx policy check network --sandbox policy-demo gist.github.com` |

## Objetivos

- Describir la arquitectura: microVM, workspace montado, proxy en el host
- Crear, inspeccionar y borrar un sandbox con el CLI `sbx`
- Controlar el acceso a la red con **presets** y reglas **allow/deny**

---

## Conceptos

### 1. ¿Por qué no alcanza con un contenedor?

Un contenedor comparte el kernel del host, y para que un agente pueda construir imágenes tendrías que montarle el socket de Docker, lo que en la práctica le da root sobre tu máquina. Sandboxes usa una **barrera de hipervisor** y le da a cada agente un **daemon de Docker privado**.

| Enfoque | Aislamiento | Acceso a Docker | Ideal para |
|---|---|---|---|
| **Sandbox (microVM)** | Total (hipervisor) | Daemon aislado | Agentes autónomos |
| Contenedor + socket montado | Parcial (namespaces) | **Daemon del host compartido** | Herramientas confiables |
| Docker-in-Docker | Parcial (privileged) | Daemon anidado | Pipelines de CI/CD |
| Directo en el host | Ninguno | Daemon del host | Desarrollo manual |

*Fuente: [arquitectura de Docker Sandboxes](https://docs.docker.com/ai/sandboxes/architecture/)*

### 2. Arquitectura

```mermaid
flowchart LR
    subgraph HOST["Tu máquina (host)"]
        WS["Workspace<br/>~/docker-ai-for-beginners"]
        KC["Keychain del sistema<br/>(API keys reales)"]
        PX["Proxy del host<br/>políticas de red + inyección de credenciales"]
        KC --- PX
    end

    subgraph VM["Sandbox (microVM)"]
        AG["Agente de código<br/>(autónomo)"]
        DD["Daemon de Docker privado"]
        CT["contenedores que el agente construye y corre"]
        AG --> DD --> CT
    end

    WS <-. "carpeta compartida<br/>(misma ruta absoluta)" .-> AG
    AG -- "todo el TCP saliente" --> PX
    PX -- "solo lo permitido" --> NET["Internet<br/>APIs de modelos, PyPI, GitHub..."]
```

Ideas clave:

- **Solo se comparte el workspace.** Se monta en la misma ruta absoluta (en Windows, verificá la ruta con `pwd` dentro del sandbox), así los errores y las rutas coinciden con tu host. Todo lo demás (paquetes, imágenes, contenedores) vive y muere con el sandbox.
- **Cada sandbox tiene su propio daemon de Docker.** Un `docker compose up` dentro del sandbox nunca aparece en el `docker ps` de tu host.
- **Todo el tráfico saliente pasa por un proxy en tu host**, que aplica la política de red.
- **Los sandboxes persisten** hasta que los borrás. Lo frenás hoy y lo retomás mañana con todo instalado.

### 3. Presets de políticas de red

La primera vez que corrés un sandbox, `sbx` te pide elegir un preset:

| Preset | Valor en el CLI | Qué hace |
|---|---|---|
| Open | `allow-all` | Todo permitido |
| **Balanced** | `balanced` | Deny por defecto, más una lista base: APIs de proveedores de IA, gestores de paquetes, hosts de código, registries, servicios cloud |
| Locked Down | `deny-all` | Nada permitido salvo que vos (o el kit del agente) agreguen una regla |

Arriba del preset agregás reglas **allow** y **deny**, globales o por sandbox. **El deny siempre gana.** En Balanced y Locked Down, un request que no matchea ninguna regla se **bloquea** y `sbx` registra un pedido de aprobación. Aprobalo (`sbx policy approval ls`) y reintentá: la aprobación vale para los requests siguientes.

---

## Práctica

### Lab 1 · Tu primer sandbox (sin API key)

Arrancamos con el agente `shell`: un sandbox con una terminal Bash y sin agente de IA. Ideal para ver el aislamiento con tus propios ojos.

**1.** Inicializá tu política de red con el preset **Balanced**:

```bash
sbx policy init balanced
```

```text
Initialized global network policy balanced
```

Si ya habías elegido un preset, `sbx` responde `global network policy is already initialized; reset it first to change it` y no cambia nada. Quedate con el que tenés: las salidas de abajo suponen Balanced.

**2.** Creá un sandbox llamado `policy-demo` para la app de ejemplo:

```bash
cd sample-app
sbx create --name policy-demo shell .
```

```text
info: "shell" now ships as a kit; resolving docker.io/sbx/shell:latest

SANDBOX
  Name:       policy-demo
  Agent:      shell
  ...
  Workspace:  C:\Users\<user>\...\sample-app → /c/Users/<user>/.../sample-app (rw)
  ...
  CPU:        8
  Memory:     16.0 GiB
...
  ✓ Created sandbox policy-demo
```

La flecha muestra dónde aparece tu carpeta dentro del sandbox. Las líneas omitidas son los digests del kit y de la imagen, y el chequeo de la imagen.

> Si falla con `connection was forcibly closed` al resolver el kit, correlo de nuevo: `sbx` consulta el registro cada vez.

**3.** Mirá el límite:

```bash
sbx exec policy-demo -- uname -r
sbx exec policy-demo -- sh -c 'pwd; echo $HOME; id -un; ls -la ~/.ssh'
```

```text
7.0.14-sailor.15-x86_64-4k
/c/Users/<user>/.../docker-ai-for-beginners/sample-app
/home/agent
agent
ls: cannot access '/home/agent/.ssh': No such file or directory
```

El kernel **no** es el de la lección 01. En Windows la carpeta conserva su ruta, escrita al estilo Linux (`/c/Users/...`). Tus archivos de SSH no están.

**4.** Tiene su propio daemon de Docker. Levantá un vecino en tu host, para que una lista vacía signifique algo:

```bash
docker run -d --rm --name trust-demo-neighbor alpine:3.22 sleep 300
docker ps --filter name=trust-demo-neighbor --format '{{.Names}}'
sbx exec policy-demo -- docker ps
docker rm -f trust-demo-neighbor
```

```text
3e4b42101b74fa4cd37a3c36d48b42092981a5d21118f1765b9d266403d205e7
trust-demo-neighbor
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
trust-demo-neighbor
```

La segunda línea es tu host mostrando el vecino. La tercera es el sandbox: solo el encabezado, ningún contenedor.

**5.** Ahora la red. Ninguna regla menciona `example.com`, así que se bloquea y queda registrado:

```bash
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
sbx exec policy-demo -- curl -s https://example.com
```

```text
403
Approval required for example.com:443.

Review and respond with:
  sbx policy approval ls
```

> ⚠️ **Mirá el código de estado final, no la primera línea.** `curl -sI` muestra `HTTP/1.1 200 OK` incluso en este pedido bloqueado, porque esa línea es del proxy. Una versión anterior de esta lección cometía ese error.
>
> El `sh -c "..."` también importa: sin él, Git Bash en Windows convierte `/dev/null` en `nul`, y el sandbox crea un archivo llamado `nul` en tu carpeta.

**6.** Permitilo **solo para este sandbox** y probá de nuevo:

```bash
sbx policy allow network --sandbox policy-demo example.com
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
```

```text
Added rule 0c860f88-1dbf-4e31-b3a6-1c88cf0e3c84 to policy local (scope: sandbox:policy-demo): example.com [tcp]
200
```

Los pasos 3 a 6 en una imagen:

<p align="center">
  <img src="../images/card-policy.es.svg" alt="Sesión de terminal de la lección 02: el sandbox tiene su propio kernel, un pedido a example.com se bloquea, una regla lo permite solo para ese sandbox, y el mismo pedido después devuelve 200." width="100%">
</p>

**7.** Bloqueá un destino, aunque el preset lo permita. El deny gana:

```bash
sbx policy check network --sandbox policy-demo registry.npmjs.org
sbx policy deny network --sandbox policy-demo registry.npmjs.org
sbx policy check network --sandbox policy-demo registry.npmjs.org
```

```text
  Allowed:     registry.npmjs.org:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-package-managers
Added rule 132bdf2e-0865-43c0-a455-20195f0b326b to policy local (scope: sandbox:policy-demo): registry.npmjs.org [tcp,udp]
  Denied:      registry.npmjs.org:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Reason:      denied by local rule rule "local:132bdf2e-0865-43c0-a455-20195f0b326b"
```

El primer check dice `Allowed` (regla `default-package-managers`), el último dice `Denied`.

**8.** Un paso más, con una **regla HTTP**: permitir lectura pero bloquear escritura:

```bash
sbx policy deny network --sandbox policy-demo example.com --method POST
sbx exec policy-demo -- curl -s -X POST https://example.com
sbx exec policy-demo -- sh -c "curl -s -o /dev/null -w '%{http_code}\n' https://example.com"
```

```text
Added rule aa25cef3-6138-474f-b6c4-d2dacc3574c9 to policy local (scope: sandbox:policy-demo): POST example.com/**
Blocked by local rule for example.com:443
200
```

**9.** Ahora la parte incómoda. Preguntá qué permite Balanced **sin ninguna regla tuya**:

```bash
sbx policy check network --sandbox policy-demo gist.github.com
sbx policy check network --sandbox policy-demo storage.googleapis.com
sbx policy check network --sandbox policy-demo pastebin.com
```

```text
  Allowed:     gist.github.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-code-and-containers
  Allowed:     storage.googleapis.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Rule:        default-cloud-infrastructure
  Denied:      pastebin.com:443
  Governance:  Local policy only
  Context:     sandbox:policy-demo
  Reason:      no matching allow rule (default deny)
```

En nuestra corrida `gist.github.com` y `storage.googleapis.com` figuraron como **Allowed**, y también `s3.amazonaws.com`. `pastebin.com` figuró como denegado. Un agente que quiera filtrar tu código no necesita un sitio exótico: **un destino permitido donde cualquiera puede escribir es una salida.** Si tu tarea no los necesita, denegalos, o arrancá desde `deny-all`.

**10.** Mirá todo lo que el sandbox intentó alcanzar:

```bash
sbx policy log policy-demo
```

```text
BLOCKED REQUESTS
SANDBOX       TYPE      HOST              PROXY     RULE                                                                                         REASON                                  LAST SEEN        COUNT
policy-demo   network   example.com:443   forward   HTTP request (query redacted)                                                                Denied by local rule                    00:07:26 2-Dec   4
policy-demo   network   example.com:443   forward   no applicable policies for op(action=net:connect:tcp, resource=net:domain:example.com:443)   No matching allow rule (default deny)   00:07:25 2-Dec   3

ALLOWED REQUESTS
SANDBOX       TYPE      HOST              PROXY            RULE          REASON   LAST SEEN        COUNT
policy-demo   network   example.com:443   forward          l7-required            00:07:27 2-Dec   4
policy-demo   network   example.com:443   forward-bypass                          00:07:25 2-Dec   4
```

Vas a ver dos tablas, bloqueados y permitidos, con la regla y el motivo de cada uno. El log se guarda **por nombre de sandbox** y sobrevive a `sbx rm`: si reutilizás un nombre, vas a ver también entradas viejas. Por eso los contadores de arriba son más altos de lo que explica una sola corrida: ya habíamos usado ese nombre.

**11.** Limpieza. Desde `sbx` 0.55, `sbx rm` rechaza un sandbox que sigue corriendo, así que frenalo primero; después te pide confirmar. Al borrar un sandbox también se borran sus reglas:

```bash
sbx stop policy-demo
sbx rm policy-demo
```

```text
Stopped sandbox policy-demo
```

Esa es la salida de `sbx stop`. Después `sbx rm` te pide confirmar en la terminal; ese mensaje no lo capturamos.

> ¿Querés correr este lab de una (para una demo o un video)? Usá [`code/policy-lab.sh`](code/policy-lab.sh) (bash) o [`code/policy-lab.ps1`](code/policy-lab.ps1) (PowerShell).

---

## Desafío

**Cerrá la salida.** En el paso 9, Balanced permitió destinos donde cualquiera puede escribir. Creá el sandbox de nuevo y, usando solo reglas de ese sandbox:

1. Bloqueá `gist.github.com`, `storage.googleapis.com` y `s3.amazonaws.com`.
2. Comprobá cada uno con `sbx policy check network --sandbox policy-demo <host>`: los tres tienen que decir `Denied`.
3. Encontrá un destino más que Balanced permita y que tu trabajo en este repositorio no necesite. `sbx policy ls policy-demo --wide` lista cada regla que aplica.

Después escribí de nuevo el contrato de confianza de tu sandbox. ¿Qué cambió en la tercera pregunta?

## Quiz

<details>
<summary>1. Tenés una regla que permite <code>example.com</code> y otra que lo bloquea. ¿Qué pasa?</summary>

Queda bloqueado. **Las reglas deny siempre tienen prioridad** sobre las allow, incluidas las que agrega el preset o un kit.
</details>

<details>
<summary>2. <code>curl -sI</code> muestra <code>HTTP/1.1 200 OK</code> para un host que ninguna regla permite. ¿El pedido pasó?</summary>

No. Esa primera línea es del proxy. Mirá el código de estado final: un pedido bloqueado termina en `403`.
</details>

<details>
<summary>3. Borraste <code>policy-demo</code> y creaste un sandbox nuevo con el mismo nombre. ¿Por qué <code>sbx policy log</code> ya muestra entradas?</summary>

El log se guarda por nombre de sandbox y sobrevive a `sbx rm`. Las reglas del sandbox se borran con él; el log no.
</details>

## Recursos

- [Documentación de Docker Sandboxes](https://docs.docker.com/ai/sandboxes/)
- [Primeros pasos con sandboxes locales](https://docs.docker.com/ai/sandboxes/get-started/)
- [Arquitectura](https://docs.docker.com/ai/sandboxes/architecture/) y [modelo de seguridad](https://docs.docker.com/ai/sandboxes/security/)
- [Why MicroVMs: The Architecture Behind Docker Sandboxes](https://www.docker.com/blog/why-microvms-the-architecture-behind-docker-sandboxes/) (blog de Docker, 16 de abril de 2026): qué hipervisor usa cada sistema operativo
- [Política de red local](https://docs.docker.com/ai/governance/local/)
- [Gestión de credenciales](https://docs.docker.com/ai/sandboxes/configuration/credentials/)
- [Referencia del CLI `sbx`](https://docs.docker.com/reference/cli/sbx/)
- [Reportar issues y feedback](https://github.com/docker/sbx-releases/issues)

## Próxima lección

[03 · Un agente trabajando](../03-agent-at-work/README.es.md)
