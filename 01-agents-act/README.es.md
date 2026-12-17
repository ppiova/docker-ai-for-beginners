# 01 · Los agentes actúan: por qué un contenedor no alcanza

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 01, Los agentes actúan: por qué un contenedor no alcanza. Ver, en cinco experimentos, por qué un contenedor no alcanza." width="100%">
</p>

> ~20 minutos · Solo Docker · Sin API key, sin `sbx`, sin agente

> **¿Tenés solo 5 minutos?** Hacé el [Experimento 5](#experimento-5--un-cambio-que-git-no-te-muestra). Solo necesita Docker y Git, lleva unos dos minutos, y muestra por qué existe este curso: un contenedor cambia tu repositorio, `git diff` no muestra nada, y tu próximo commit corre su código en tu máquina.

## Introducción

Una carga de trabajo corre el código que le diste. Un agente de código **decide** qué ejecutar, qué leer y qué cambiar. Así lo dijo Docker al presentar su nueva dirección: ["agents aren't workloads. Agents are actors."](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) (los agentes no son cargas de trabajo: actúan).

En esta lección el agente sos vos. Vas a correr cinco experimentos chicos con contenedores comunes y ver con tus propios ojos qué protegen y qué no. No hay IA de por medio: si un comando de shell puede hacerlo, un agente también.

## Contrato de confianza

Cada lección de este curso responde las mismas cuatro preguntas y te muestra cómo comprobar cada respuesta.

| Pregunta | Respuesta para un contenedor común | Comprobalo |
|---|---|---|
| ¿En qué confío? | En el kernel que comparten todos los contenedores | Experimento 1 |
| ¿Qué ve el agente? | Lo que montás y las variables que le pasás | Experimentos 2 y 5 |
| ¿A dónde se conecta? | A cualquier lado, salvo que digas otra cosa | Experimento 3 |
| **¿Qué no protege esto?** | Todo lo que montás, y tu motor de Docker entero si montás su socket | Experimentos 4 y 5 |

## Objetivos

- Explicar la diferencia entre aislar una carga de trabajo y contener a quien actúa
- Mostrar qué comparte un contenedor común con su host
- Demostrar por qué es riesgoso montar el socket de Docker o un repositorio Git
- Usar las cuatro preguntas del contrato de confianza

---

## Práctica

> Las salidas de abajo se capturaron en Windows 11 con Docker Desktop (Engine 29, WSL 2) en noviembre de 2026. Las tuyas van a diferir en versiones e IDs.
>
> En Windows usá Git Bash y corré antes `export MSYS_NO_PATHCONV=1`, así no reescribe las rutas del contenedor. Trabajá en una carpeta de un disco real, como tu carpeta de usuario: desde el `/tmp` de Git Bash, el experimento 5 monta una carpeta vacía.

### Experimento 1 · Un kernel para todos

```bash
docker run --rm alpine:3.22 uname -r
docker info --format '{{.KernelVersion}}'
```

```text
6.6.87.2-microsoft-standard-WSL2
6.6.87.2-microsoft-standard-WSL2
```

El contenedor y el motor informan el **mismo kernel**. Un contenedor es un proceso con una vista restringida, no otra máquina. (En Windows y macOS ese kernel es el de la VM de Docker Desktop. En Linux es el tuyo.)

### Experimento 2 · Los secretos que le pasás son secretos que tiene

```bash
docker run --rm -e DEMO_API_KEY=not-a-real-key alpine:3.22 printenv DEMO_API_KEY
```

```text
not-a-real-key
```

Un agente necesita la clave de un modelo para trabajar. Pasada así, cualquier cosa que corra en el contenedor puede leerla y mandarla a otro lado.

### Experimento 3 · La red está abierta por defecto

```bash
docker run --rm alpine:3.22 wget -q -O /dev/null -T 10 https://example.com && echo reached
docker run --rm --network none alpine:3.22 wget -q -O /dev/null -T 5 https://example.com
```

```text
reached
wget: bad address 'example.com'
```

Es todo o nada. Un agente necesita *algo* de red (su modelo, un registro de paquetes) y vos querés elegir cuál.

### Experimento 4 · El socket de Docker es el motor entero

Los agentes necesitan construir imágenes y correr tests, así que es tentador montar el socket. Levantá un vecino inofensivo y miralo desde otro contenedor:

```bash
docker run -d --rm --name trust-demo-neighbor alpine:3.22 sleep 300
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock docker:cli docker ps --filter name=trust-demo-neighbor --format '{{.Names}}'
docker rm -f trust-demo-neighbor
```

```text
trust-demo-neighbor
```

El contenedor ve **tus** contenedores. Con el mismo socket podría frenarlos, leer sus variables o levantar uno nuevo con cualquier carpeta de tu disco montada.

### Experimento 5 · Un cambio que Git no te muestra

<p align="center">
  <img src="images/card-hook.es.svg" alt="Sesión de terminal de la lección 01: un contenedor escribe un hook de Git, git status y git diff no imprimen nada, y el commit siguiente imprime HOOK RAN ON YOUR MACHINE." width="100%">
</p>

Este es el más importante. Creá un repositorio **descartable** y dejá que un contenedor escriba en él, como haría un agente:

```bash
mkdir trust-demo && cd trust-demo
git init -q && git -c user.name=demo -c user.email=demo@example.com commit -q --allow-empty -m start
docker run --rm -v "$PWD:/work" -w /work alpine:3.22 sh -c 'printf "#!/bin/sh\necho HOOK RAN ON YOUR MACHINE\n" > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit'
git status --short
git diff --stat
```

`git status` y `git diff` no muestran **nada**. Ahora hacé un commit, como después de revisar el trabajo de un agente:

```bash
git -c user.name=demo -c user.email=demo@example.com commit --allow-empty -m demo
```

```text
HOOK RAN ON YOUR MACHINE
[master 179d6ff] demo
```

El código se escribió dentro de un contenedor y **corrió en tu máquina**, con tus permisos. Revisar el diff no sirvió. (Tu rama puede llamarse `main`.)

Limpieza:

```bash
cd .. && rm -rf trust-demo
```

## Qué aprendiste

Los cinco experimentos en una imagen. Cada flecha es algo que un contenedor común le deja hacer al agente:

```mermaid
flowchart LR
    subgraph C["Un contenedor común"]
        A["El agente<br/>(vos, en esta lección)"]
    end
    subgraph H["Tu máquina"]
        K["Kernel"]
        S["Los secretos que le pasás"]
        N["Cualquier destino de red"]
        E["Tu motor de Docker"]
        G["Tu repositorio, con .git/ incluido"]
    end
    A -- "1 · lo comparte" --> K
    A -- "2 · puede leerlos" --> S
    A -- "3 · puede llegar" --> N
    A -- "4 · lo controla por el socket" --> E
    A -- "5 · deja código que corre después" --> G
```

| Querés | Un contenedor común te da | Qué suman las próximas lecciones |
|---|---|---|
| Un límite real | Un kernel compartido | Una microVM con kernel propio (02) |
| Poder construir y probar | Tu motor, a través del socket | Un daemon de Docker privado (02) |
| Red limitada | Todo o nada | Una política por destino (02) |
| Claves que el agente use pero no lea | Variables en texto plano | Un proxy que las inyecta (03) |
| Cambios que puedas revisar | Archivos invisibles en `.git/` | Clone mode (04) |

Fijate en la última fila: **un sandbox más fuerte no resuelve por sí solo el experimento 5.** Si compartís tu working tree con escritura, el problema es compartirlo. De eso trata la lección 04.

## Desafío

Elegí una configuración de agente que ya uses: una extensión del editor, un CLI, un contenedor. Escribí su contrato de confianza: cuatro preguntas, cuatro respuestas y **un comando que pruebe cada respuesta**. Si no encontrás el comando, encontraste algo que estabas suponiendo.

## Quiz

<details>
<summary>1. ¿Por qué "los agentes actúan" es más que un eslogan?</summary>

Una carga de trabajo ejecuta instrucciones que elegiste vos. Un agente las elige, muchas veces después de leer texto que no controlás. No podés revisar de antemano lo que va a hacer, así que limitás lo que *puede* hacer.
</details>

<details>
<summary>2. ¿Por qué es riesgoso montar el socket de Docker en el contenedor de un agente?</summary>

Porque le da el control de tu motor: puede ver, frenar y crear contenedores, incluido uno con tu disco montado.
</details>

<details>
<summary>3. ¿Por qué <code>git diff</code> no mostró el hook?</summary>

Git no versiona el contenido de `.git/`. Ahí viven los hooks y la configuración local, y Git los ejecuta en tu máquina.
</details>

## Recursos

- [Meet the New Docker: Built to Run on Trust](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) (blog de Docker, 19 de noviembre de 2026)
- [Docker Sandboxes vs. Containers: Key Differences](https://www.docker.com/blog/docker-sandboxes-vs-containers/) (blog de Docker, 5 de noviembre de 2026)
- [Modelo de seguridad de Docker Sandboxes](https://docs.docker.com/ai/sandboxes/security/)

## Próxima lección

[02 · Tu primer sandbox](../02-first-sandbox/README.es.md)
