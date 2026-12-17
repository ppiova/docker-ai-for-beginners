# 06 · Cloud Sandboxes: empezá en tu laptop, terminá en la nube

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 06: Cloud Sandboxes. Empezar en tu laptop y terminar en la nube." width="100%">
</p>

> ~45 minutos · CLI `sbx` 0.54+ · Docker Agentic Platform (pago por uso) · Cualquier agente soportado

> **USD 250 de crédito gratis en Cloud Sandboxes.** Las altas nuevas hasta el **31 de enero de 2027** reciben USD 250 de crédito de cómputo, uno por cuenta. **Piden tarjeta de crédito al registrarte y cobran lo que exceda el crédito.** Son aproximadamente **más de 1.700 horas** del tamaño de sandbox por defecto. Pedilo en **[docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/)** antes de arrancar esta lección.

> **¿Tenés solo 5 minutos?** Los labs necesitan la cuenta paga. Leé [Local vs nube de un vistazo](#1-local-vs-nube-de-un-vistazo) y [¿Local o nube?](#local-o-nube) para decidir si la necesitás.

## Introducción

Los sandboxes locales (lecciones [02](../02-first-sandbox/README.es.md) a [05](../05-your-editor/README.es.md)) son gratis y buenísimos. Pero a veces tu laptop no es el mejor lugar para un agente:

- La tarea dura **horas** y querés cerrar la laptop e irte a tu casa.
- Querés correr **varios agentes en paralelo** sin fundir tu CPU.
- Tu máquina **no puede virtualizar** localmente (una VM corporativa, una máquina vieja, una laptop bloqueada).
- Querés **compartir una preview funcionando** con alguien del equipo mediante una URL.

**Cloud Sandboxes** corre las mismas microVMs en **infraestructura administrada por Docker**. El mismo CLI `sbx`, solo agregás `--cloud`. Y con `sbx move`, un sandbox puede **viajar** entre tu laptop y la nube.

> ⚠️ Todavía no se corrió de punta a punta en un sandbox real: mirá [qué está probado](../docs/lab-validation.md).

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En la infraestructura de Docker, en lugar de tu máquina | `sbx --cloud diagnose` |
| ¿Qué ve el agente? | Solo lo que clonás o copiás al sandbox | `sbx --cloud exec helpdesk-cloud ls /home/agent/workspace` |
| ¿A dónde se conecta? | A donde permite la política **de la nube**. Las reglas locales no aplican | `sbx --cloud policy ls` |
| **¿Qué no protege esto?** | Tu factura, que tu código salga de tu máquina y cualquier puerto que publiques: su URL es **pública** | `sbx --cloud ls` y `sbx --cloud port ls helpdesk-cloud` |

## Objetivos

Al terminar esta lección vas a poder:

- Explicar cuándo conviene un sandbox **en la nube** y cuándo uno **local**, y qué cambia
- Activar el acceso a la nube, iniciar sesión y verificarlo con `sbx --cloud diagnose`
- Crear sandboxes en la nube, conectarte, desconectarte y borrarlos
- Controlar **duración y costo** con `--ttl`, `--on-timeout`, tamaños y stop/resume
- Exponer un servicio con una **URL HTTPS pública**
- **Mover** un sandbox de tu laptop a la nube y de vuelta con `sbx move`

---

## Conceptos

### 1. Local vs nube de un vistazo

| | Sandbox local | Sandbox en la nube |
|---|---|---|
| Cómputo | Tu máquina | Administrado por Docker (`linux/amd64`, `linux/arm64`) |
| Workspace | Monta carpetas del host (direct o clone mode) | **Sin acceso al host**: cloná un repo o usá `sbx --cloud cp` |
| Puertos | `localhost:<puerto>` en tu máquina | Una **URL HTTPS pública** |
| Secrets | Store local (`sbx secret …`) | Store **separado** en la nube (`sbx --cloud secret …`) |
| Política de red | Reglas locales, más la política de tu cuenta | La política de tu cuenta más reglas por sandbox (sin reglas por método/ruta HTTP). **La política de la cuenta también se aplica a los sandboxes locales** |
| Duración | Hasta que lo borrás | **Expira** (1 hora por defecto, extensible hasta 24 h) |
| Costo | Gratis | Pago por uso, por segundo |

> **Idea clave:** `--cloud` cambia el **backend**. `sbx ls` y `sbx --cloud ls` muestran sandboxes distintos; secrets y templates **no se comparten** entre ellos. La política de red es la excepción: mirá el Lab 0.

### 2. Duración: TTL y acciones al expirar

Los sandboxes en la nube expiran para que no pagues por trabajo olvidado. Vos elegís qué pasa al expirar:

```mermaid
stateDiagram-v2
    [*] --> Corriendo: sbx --cloud create / run
    Corriendo --> Frenado: expira el TTL<br/>(--on-timeout stop)
    Corriendo --> Corriendo: expira el TTL<br/>(--on-timeout restart)
    Corriendo --> [*]: expira el TTL<br/>(--on-timeout delete)
    Corriendo --> Frenado: sbx --cloud stop
    Frenado --> Corriendo: sbx --cloud attach<br/>(nuevo período de TTL)
    Corriendo --> [*]: sbx --cloud rm
    Frenado --> [*]: sbx --cloud rm
    note right of Frenado: Sin costo de cómputo<br/>mientras está frenado
```

- TTL por defecto: **1 hora**. Lo extendés con `sbx --cloud ttl +30m <nombre>`. El servicio define hasta cuánto: en el lanzamiento eran **24 h** desde la creación, y `sbx --cloud ttl --help` muestra el límite de hoy.
- Desde `sbx` 0.57.0, `--ttl none` al crear da un sandbox sin vencimiento. Un sandbox corriendo se cobra hasta que lo frenás o lo borrás, así que usalo con cuidado.
- Si no elegís `--on-timeout`, el servidor **frena** los sandboxes que se pueden retomar y **borra** el resto. Cuando tu trabajo importa, poné `--on-timeout stop` explícitamente.

### 3. Tamaños y costo

| Tamaño | vCPU | Memoria | Precio / hora* | Horas con el crédito de USD 250 |
|---|---|---|---|---|
| micro | 1 | 2 GiB | USD 0,07 | ~3.571 |
| **small** (por defecto) | 2 | 4 GiB | USD 0,14 | ~1.786 |
| medium | 4 | 8 GiB | USD 0,28 | ~893 |
| large | 8 | 16 GiB | USD 0,56 | ~446 |
| xl | 16 | 32 GiB | USD 1,12 | ~223 |

\* *Precios de lanzamiento (septiembre 2026). El cómputo se mide **por segundo**; los sandboxes frenados, los volúmenes y el tráfico de salida no se cobran. Tu proveedor de LLM cobra el uso del modelo por separado. Revisá los [precios actuales](https://www.docker.com/blog/introducing-cloud-sandboxes-start-on-your-laptop-finish-in-the-cloud/).*

Desde `sbx` 0.57.0 elegís el tamaño por nombre con `--type`, por ejemplo `sbx --cloud create --type medium --name helpdesk-cloud claude`. Usá `--type` o CPU y memoria explícitas, no las dos cosas. Esto sale de las [notas de la versión 0.57.0](https://github.com/docker/sbx-releases/releases/tag/v0.57.0); no lo corrimos.

Estimá tu propio escenario con [`code/cost.py`](code/cost.py):

```bash
python3 06-cloud/code/cost.py --size small --hours 2 --sandboxes 5
# 5 x small (2 vCPU, 4 GiB) for 2 h = $1.40
```

### 4. Moverse entre la laptop y la nube

```mermaid
flowchart LR
    subgraph L["Local"]
        A["sandbox helpdesk-mobile<br/>archivos en /home/agent/workspace"]
    end
    subgraph C["Nube"]
        B["moved-helpdesk-mobile-xxxx<br/>(ID nuevo, mismos archivos)"]
    end
    A -- "sbx move helpdesk-mobile --to cloud" --> B
    B -- "sbx move &lt;nombre&gt; --to local" --> A
```

`sbx move` copia un **snapshot del filesystem** y crea un sandbox nuevo del otro lado. **No** es una migración en vivo:

| Se mueve | No se mueve |
|---|---|
| Archivos del filesystem del sandbox (por ejemplo `/home/agent/workspace`) | Workspaces montados del host y volúmenes de clone mode |
| Paquetes, herramientas e imágenes de Docker dentro del sandbox | Procesos corriendo, memoria, sockets abiertos |
| Credenciales que un agente guardó en archivos ⚠️ | Secrets administrados, reglas de red locales |

> ⚠️ Como las carpetas del host no se mueven, un sandbox que pensás mover tiene que tener el código **adentro** (un sandbox *sin montaje* con el repo clonado). Eso es lo que armás en el Lab 3.

---

## Práctica

### Lab 0 · Activá el acceso a la nube

**1.** Pedí el crédito en [docker.com/c/sbx-promo](https://www.docker.com/c/sbx-promo/), después abrí la [consola de Docker Agentic Platform](https://agentic-platform.docker.com/) y activá el plan **pay-as-you-go** con tu cuenta **personal** de Docker.

**2.** Asegurate de tener un `sbx` reciente (0.54+), iniciá sesión con la **misma** cuenta y verificá el acceso:

```bash
sbx version
sbx login
sbx --cloud diagnose
```

**3.** Definí una política de red por defecto razonable para tus sandboxes en la nube (servicios comunes de desarrollo permitidos, el resto bloqueado):

```bash
sbx --cloud policy init balanced
```

> ⚠️ **Esto cambia más que la nube.** Los comandos `sbx --cloud policy` a nivel de cuenta editan tu política de gobernanza de Docker, y la [documentación](https://docs.docker.com/ai/sandboxes/cloud/network-policy/) de Docker dice que esa política también se aplica a los sandboxes locales. Este paso no lo corrimos. Después de hacerlo, revisá tus reglas locales con `sbx policy ls`.

### Lab 1 · Tu primer sandbox en la nube

**1.** Guardá la credencial de tu agente en el store de secrets **de la nube** (los secrets locales no se trasladan). Definí `AGENT` como en la lección 03 y usá el nombre de servicio que corresponda en estos comandos.

```bash
# Inicio de sesión con tu cuenta de OpenAI (OAuth)...
sbx --cloud secret set openai --oauth
# ...o una API key
sbx --cloud secret set openai
```

**2.** Creá un sandbox **sin conectarte**. Dale un TTL de 2 horas que **frene** (no borre) al expirar, y permití GitHub para clonar el repo:

```bash
sbx --cloud create --name helpdesk-cloud \
  --ttl 2h --on-timeout stop \
  --allow-network github.com:443 \
  "$AGENT"
```

**3.** Los sandboxes en la nube no ven tu disco, así que cloná el repo del curso **adentro**:

```bash
sbx --cloud exec helpdesk-cloud git clone \
  https://github.com/ppiova/docker-ai-for-beginners.git \
  /home/agent/workspace/docker-ai-for-beginners
```

**4.** Conectate al agente y pegá la tarea de [`code/AGENT_TASK.md`](code/AGENT_TASK.md) (un rate limiter para `/ask`, con tests corridos en Docker):

```bash
sbx --cloud attach helpdesk-cloud
```

**5.** Y ahora la magia: apretá **`Ctrl+\`** para **desconectarte**. El agente sigue trabajando en la nube. Si querés, cerrá la laptop.

**6.** Revisalo más tarde:

```bash
sbx --cloud ls
sbx --cloud ttl helpdesk-cloud         # ¿cuánto falta para que expire?
sbx --cloud ttl +30m helpdesk-cloud    # ¿necesitás más tiempo? extendelo
sbx --cloud attach helpdesk-cloud      # volvé a entrar
```

**7.** Cuando termine, traé el resultado como un patch y aplicalo en una rama limpia (un patch hecho desde `main` puede no aplicar sobre los cambios de las lecciones 03 y 05):

```bash
git switch -c lab-06 main
sbx --cloud cp helpdesk-cloud:/home/agent/workspace/changes.patch ./changes.patch
git apply --check changes.patch && git apply changes.patch
git diff --stat
```

> **Limitación conocida:** dentro de los sandboxes en la nube, `docker exec`, `docker compose exec` y los **healthchecks** pueden apuntar al filesystem de la VM del sandbox en vez del contenedor. Por eso la tarea usa `docker compose run` (el comando principal del contenedor), que funciona bien. Ver [Docker exec and healthchecks](https://docs.docker.com/ai/sandboxes/cloud/usage/#docker-exec-and-healthchecks).

### Lab 2 · Compartí una preview con una URL pública

**1.** Pedile al agente (conectado) que levante la API:

> Run `cd sample-app && API_BIND=0.0.0.0 docker compose up -d --build api` and confirm it answers on port 8000.

**2.** Exponé el puerto del sandbox:

```bash
sbx --cloud port publish helpdesk-cloud 8000
```

El comando muestra una **URL HTTPS pública**. Abrí `<url>/docs` y compartila con alguien del equipo.

**3.** Tratá esa URL como **pública**: cualquiera con el link puede entrar. Sacala cuando termines:

```bash
sbx --cloud port unpublish helpdesk-cloud 8000
```

### Lab 3 · Empezá en tu laptop, terminá en la nube

**1.** Creá un sandbox local **sin montaje** (sin carpeta del host, así todo vive adentro) y cloná el repo ahí:

```bash
sbx create --name helpdesk-mobile "$AGENT"
sbx exec helpdesk-mobile git clone \
  https://github.com/ppiova/docker-ai-for-beginners.git \
  /home/agent/workspace/docker-ai-for-beginners
```

**2.** Empezá a trabajar en local. Conectate y pedile al agente algo chico, por ejemplo *"In `docker-ai-for-beginners/sample-app`, add two new FAQs about shipping to `data/faqs.json` and a test that checks they are found."*

```bash
sbx run --name helpdesk-mobile
```

**3.** Hora de irte de la oficina. Asegurate de que la nube tenga la credencial del agente (Lab 1) y **mové** el sandbox:

```bash
sbx move helpdesk-mobile --to cloud --ttl 4h --on-timeout stop
```

El CLI te avisa qué no se traslada (reglas de red locales, secrets administrados). ¡Leé los avisos!

**4.** Buscá tu sandbox en la nube (el destino se llama `moved-helpdesk-mobile` más un sufijo único corto) y seguí:

```bash
sbx --cloud ls
sbx --cloud attach <nombre-del-sandbox-en-la-nube>
```

Los archivos, las herramientas instaladas y las imágenes de Docker están todos ahí. Solo se reinician los procesos.

**5.** ¿Volviste a tu casa? Traelo de vuelta a tu laptop:

```bash
sbx move <nombre-del-sandbox-en-la-nube> --to local --name helpdesk-back
sbx run --name helpdesk-back
```

> ⚠️ **Ojo con:**
> - **Arquitectura:** un move no convierte entre `amd64` y `arm64`. Moverlo desde una Mac con Apple silicon requiere `arm64` en tu cuenta de la nube. Para nube → local, creá los sandboxes en la nube con un `--platform` que coincida con tu máquina.
> - **Credenciales guardadas en archivos** (por ejemplo, por un inicio de sesión interactivo dentro del sandbox) viajan **con** el snapshot. Borralas antes de mover si no querés que se copien.
> - **Disco:** un move de nube → local puede necesitar hasta 32 GiB de espacio temporal.

### Lab 4 · Archivos de entorno en la nube *(experimental, opcional)*

Describí el sandbox de la nube en un archivo, como hiciste en local en la lección 04. Ver [`code/cloud.sbxenv.yaml`](code/cloud.sbxenv.yaml).

> Acordate de la regla de la lección 04: los archivos de entorno pueden correr comandos en tu host, así que nunca corras uno desde una carpeta donde un agente pueda escribir. Un sandbox local monta este repositorio, así que tomá la versión **publicada** y correla desde afuera del workspace:

```bash
git show origin/main:06-cloud/code/cloud.sbxenv.yaml > ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env plan   ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env create --ttl 2h --on-timeout delete ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud env run    ~/helpdesk-cloud.sbxenv.yaml
```

### Limpieza (y dejá de pagar)

```bash
sbx --cloud ls                         # ¿qué sigue corriendo?
sbx --cloud stop helpdesk-cloud        # pausar: sin costo de cómputo mientras está frenado
sbx --cloud rm helpdesk-cloud          # borrar definitivamente
sbx --cloud stop <nombre-del-sandbox-en-la-nube>
sbx --cloud rm <nombre-del-sandbox-en-la-nube>
sbx stop helpdesk-mobile helpdesk-back   # sbx rm rechaza un sandbox local que sigue corriendo
sbx rm helpdesk-mobile helpdesk-back
sbx --cloud env rm ~/helpdesk-cloud.sbxenv.yaml
sbx --cloud secret rm openai           # la credencial guardada en el lab 1
rm changes.patch && git switch main     # el patch y la rama del lab 2
```

Después revisá tu consumo y el crédito restante en la consola: [Usage & billing](https://agentic-platform.docker.com/usage) (puede tardar hasta 48 h en actualizarse).

---

## ¿Local o nube?

| Situación | Elegí |
|---|---|
| Tarea rápida y tu máquina soporta sandboxes locales | Local (gratis) |
| Necesitás GPU, USB u otro hardware del host | Local |
| Tarea larga y te querés desconectar | Nube |
| Varios agentes en paralelo | Nube |
| Tu máquina no puede correr VMs locales | Nube |
| Compartir una preview por URL | Nube |
| Arrancar rápido en local y después pasarlo | Local → nube con `sbx move` |

## Desafío

**En paralelo.** Creá **tres** sandboxes en la nube (`--ttl 1h --on-timeout delete`), cada uno con el repo clonado adentro. Dale a cada agente una mejora distinta para el HelpDesk Assistant (por ejemplo: búsqueda difusa, un endpoint `/feedback`, un set de FAQs en español) y **desconectate** de los tres.

1. Antes de empezar, estimá el costo con `code/cost.py`.
2. Cuando terminen, traé los tres patches y comparalos.
3. Revisá el consumo real en la consola. ¿Qué tan cerca estuvo tu estimación?

## Quiz

<details>
<summary>1. Guardaste tu key de OpenAI con <code>sbx secret set openai</code>. ¿Por qué tu sandbox en la nube te sigue pidiendo credenciales?</summary>

Local y nube usan stores de secrets **separados**. Guardala de nuevo con `sbx --cloud secret set openai`.
</details>

<details>
<summary>2. Creaste un sandbox en la nube sin <code>--ttl</code> ni <code>--on-timeout</code>. ¿Qué pasa después de una hora?</summary>

Expira el TTL por defecto (1 hora) y el servidor **frena** el sandbox si se puede retomar; si no, lo **borra**. Poné `--on-timeout stop` explícitamente cuando el trabajo importa.
</details>

<details>
<summary>3. Moviste a la nube un sandbox en direct mode (con la carpeta de tu proyecto montada). ¿Dónde está tu código?</summary>

No está. Los workspaces montados del host **no se mueven**. Solo se mueve el filesystem propio del sandbox. Usá un sandbox sin montaje con el repo clonado adentro, o copiá archivos con `sbx --cloud cp`.
</details>

<details>
<summary>4. ¿Te cobran mientras un sandbox en la nube está frenado?</summary>

No. El cómputo se mide por segundo **mientras corre**. Los sandboxes frenados, los volúmenes y el tráfico de salida no se cobran. El uso del modelo lo cobra tu proveedor de LLM.
</details>

<details>
<summary>5. ¿Por qué usar <code>docker compose run</code> en vez de <code>docker compose exec</code> en un sandbox en la nube?</summary>

Por una limitación conocida: los comandos basados en `docker exec` (incluidos `compose exec` y los healthchecks) pueden llegar al filesystem de la VM del sandbox en vez del contenedor. El comando principal de un contenedor, como el que arranca `run`, funciona bien.
</details>

## Contale a Docker qué te pareció

El equipo de Docker pide explícitamente feedback sobre qué funciona, qué no, y dónde lo harías distinto. Si algo de esta lección se rompió o te sorprendió, abrí un issue en [docker/sbx-releases](https://github.com/docker/sbx-releases/issues) (y en [este repo](https://github.com/ppiova/docker-ai-for-beginners/issues) así actualizamos la lección).

## Recursos

- [Introducing Cloud Sandboxes (blog de Docker)](https://www.docker.com/blog/introducing-cloud-sandboxes-start-on-your-laptop-finish-in-the-cloud/)
- [Docs de cloud sandboxes](https://docs.docker.com/ai/sandboxes/cloud/) · [Local vs nube](https://docs.docker.com/ai/sandboxes/cloud/local-vs-cloud/) · [Mover un sandbox](https://docs.docker.com/ai/sandboxes/cloud/move/)
- [Política de red en la nube](https://docs.docker.com/ai/sandboxes/cloud/network-policy/) · [Credenciales en la nube](https://docs.docker.com/ai/sandboxes/cloud/credentials/)
- [Alta y facturación](https://docs.docker.com/agentic-platform/signup/)
- [Crédito de USD 250 en Cloud Sandboxes](https://www.docker.com/c/sbx-promo/)

## Próxima lección

[07 · Tu modelo en Azure, sin claves](../07-azure-foundry/README.es.md) *(opcional)*
