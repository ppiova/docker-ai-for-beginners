# 09 · Modelos locales

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 09: Modelos locales. Correr el agente con un modelo en tu máquina, y probar a dónde fue el prompt." width="100%">
</p>

> ~60 minutos, casi todos esperando al modelo · CLI `sbx` 0.55 o posterior · 1 GB de disco libre, y 13 GB más para el Lab 5 · Sin API key y sin cuenta para el modelo
>
> **La selección de modelo en `sbx` es experimental**: los flags y las salidas pueden cambiar. Corrida de verdad en Windows 11 con `sbx` 0.55.0 y **Claude Code** el 2 de diciembre de 2026, en una máquina con 8 hilos de CPU, 32 GB de memoria y **sin GPU**. Las salidas de abajo son de esa corrida, recortadas donde ves `...`. Tus tiempos van a ser otros. Con Codex se corrió un solo prompt. Corrida de nuevo en `sbx` 0.57.0 con Claude Code 2.1.351 (17 de diciembre de 2026): los labs 1, 2, 4 y 5 dieron los mismos resultados, y la tarea del Lab 5 tardó 16 minutos 15 segundos con `qwen3.5:4b`. Más tarde ese día el Lab 5 pasó a `gpt-oss:20b`, y sus salidas son de esa corrida (mirá [por qué](#lab-5--un-modelo-más-grande-una-tarea-de-verdad)). En el Lab 3 el modelo chico estuvo menos estable que antes: el mismo prompt de una palabra tuvo respuesta en 3 segundos, tuvo otra respuesta, o no tuvo ninguna en 12 minutos, porque Claude Code ahora vuelve a preguntar cuando el modelo no devuelve nada que pueda mostrar. Todavía no se corrió en macOS ni en Linux: mirá [qué está probado](../docs/lab-validation.md).

> **¿Tenés solo 5 minutos?** Los labs bajan un modelo y lo esperan. Leé el [concepto 3](#3-un-agente-manda-mucho-más-que-tu-prompt): un prompt de seis palabras le llegó al modelo como 17.600 tokens, y en una máquina sin GPU una respuesta de una palabra tardó 1 min 41 s. Después leé el [Lab 4](#lab-4--probá-a-dónde-fue-el-prompt), que prueba a dónde fue el prompt.

## Introducción

En todas las lecciones hasta acá el modelo vivía en otro lado. Tu prompt viajaba a un proveedor, y también cada archivo que el agente decidía leer. La [lección 03](../03-agent-at-work/README.es.md) mantuvo la key lejos del agente. No mantuvo tu código en tu máquina.

Acá el modelo corre en tu máquina: sin key, sin factura, y sin ningún lugar a donde pueda ir el prompt. Esa es la promesa, y esta lección la comprueba. Miramos a qué se conectó el sandbox, y el agente igual llamó a su proveedor. Bloqueamos ese host, y un modelo local hizo una tarea de verdad de todos modos.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En quien publicó el archivo del modelo, y en `llmman`, el servidor de modelos que vino con `sbx`. Nada comprobó una firma del modelo | Lab 2, y desafío 2 |
| ¿Qué ve el agente? | El mismo repositorio de antes, y la lista de modelos de tu host. Para el modelo tiene una key de relleno: no hay una de verdad para llevarse | Lab 2, paso 3, y Lab 5, paso 2 |
| ¿A dónde se conecta? | Al modelo en tu host, y a lo que tu política permita. En nuestra corrida Claude Code también llamó a `api.anthropic.com`, donde no lo esperaba ningún modelo | Lab 4 |
| **¿Qué no protege esto?** | Lo que el agente manda a otros lados, hasta que lo bloqueás. Tus prompts, que ahora están en un archivo de texto en tu disco. Y las respuestas: un modelo chico se equivoca con seguridad | Labs 3 a 5 |

## Objetivos

- Arrancar un agente de código con un modelo que corre en tu máquina
- Probar a dónde fue un prompt, en vez de suponerlo
- Encontrar lo que "local" deja en tu disco
- Medir lo que cuesta un modelo local en tu hardware, en tiempo y en calidad
- Decir cuándo un modelo local es la opción correcta

---

## Conceptos

### 1. A dónde va la llamada al modelo

`sbx run --model` le da al agente otra dirección para su modelo: tu host, no el proveedor. El agente no nota la diferencia. Habla la misma API con un servidor de modelos llamado `llmman`, que se instala con `sbx` y que arranca su daemon.

```mermaid
flowchart LR
    subgraph S["Sandbox"]
        A["Agente"]
    end
    subgraph H["Tu máquina"]
        P["Proxy del host<br/>tu política de red"]
        L["llmman<br/>servidor de modelos"]
        M["Archivo del modelo"]
    end
    A --> P
    P -->|"llamadas al modelo"| L
    L --> M
    P -.->|"todo lo demás que la política permita"| I["Internet"]
```

La línea punteada es la que hay que mirar. Un modelo local mueve el modelo. No cierra la red.

### 2. Un modelo es un archivo que alguien publicó

`qwen3.5:0.8b` es un nombre corto de `docker.io/ai/qwen3.5:0.8b`. Se baja de Docker Hub igual que una imagen, y trae las preguntas de la [lección 08](../08-the-image/README.es.md): quién lo publicó, y que un tag es un nombre que se mueve.

Hay una diferencia. Un Dockerfile se puede leer, y un escáner puede listar los paquetes de una imagen. Un modelo son miles de millones de números: nadie lo lee, y ningún escáner te dice qué va a responder. Lo que tenés es el nombre de quien lo publica.

### 3. Un agente manda mucho más que tu prompt

Vos escribís una línea. El agente le suma sus instrucciones y la descripción de cada herramienta que tiene. En nuestra corrida, un prompt de seis palabras le llegó al modelo como **17.600 tokens** con Claude Code.

Un modelo alojado lee eso en un momento. Tu máquina puede que no:

| Lo que medimos (8 hilos de CPU, sin GPU) | `qwen3.5:0.8b` | `qwen3.5:4b` | `gpt-oss:20b` |
|---|---|---|---|
| Descarga | 737.5 MB | 3.4 GB | 12.1 GB |
| Lectura | unos 190 tokens por segundo | 30 a 55 tokens por segundo | no se midió |
| Escritura | unos 14 tokens por segundo | unos 4,5 tokens por segundo | no se midió |
| Una respuesta de una palabra | 1 min 41 s | 7 min 29 s la primera vez, después 6 s | más de 10 min la primera vez, después 96 s y 12 s |
| La tarea del Lab 5 | no se probó | hecha tres veces, en 13 a 17 min; la cuarta dijo que estaba hecha y no cambió nada | hecha dos veces, en 23 min y 48 min |

Una GPU cambia mucho estos números. Medí los tuyos en el Lab 3 antes de planear un día de trabajo sobre un modelo local.

### 4. Local habla del modelo, no del agente

El agente sigue siendo un programa de un proveedor, con conexiones propias. Mover el modelo no cambia lo demás que hace. El control es el mismo de la [lección 02](../02-first-sandbox/README.es.md): la política de red, en tu host, donde el agente no la puede editar.

### ¿Cuándo es la opción correcta un modelo local?

| Lo es, cuando | No lo es, cuando |
|---|---|
| El código o los datos no pueden llegar a un proveedor | Necesitás la mejor respuesta que existe |
| Trabajás sin conexión | La tarea es larga y estás apurado |
| Querés probar cosas sin una factura | Tu máquina tiene poca memoria y no tiene GPU |

---

## Práctica

> Antes de empezar: [lección 02](../02-first-sandbox/README.es.md) hecha, y Docker corriendo para el último paso del Lab 5. Corré todo desde la **raíz del repositorio**.

### Lab 1 · Activala

**1.** La selección de modelo está detrás de un ajuste. Activalo:

```bash
sbx settings set feature.model true
```

```text
Updated setting feature.model
  Value:   {"enabled":true,"variant":"","variantPayload":""}
  Source:  override
```

También necesita que `sbx settings get platform.allowExperimentalFeatures` diga `true`. El nuestro lo decía sin que lo tocáramos.

**2.** Buscá un modelo. `llmman` se instaló en la misma carpeta que `sbx`:

```bash
llmman search --no-pager --registry docker -n 3 qwen3.5
```

```text
NAME                                     PULLS     LIKES    UPDATED         FIT
docker.io/ai/qwen3.5                     894.6K    11       1 week ago      67%
docker.io/ignaciolopezluna020/qwen3.5    135       0        8 months ago    -
```

Dos publicadores tienen un modelo con el mismo nombre. `docker.io/ai` es el catálogo de Docker, y es a donde resolvió un nombre corto como `qwen3.5:0.8b` en nuestra corrida. `FIT` es cuánto de la memoria para modelos de esta máquina ocuparía la descarga por defecto.

### Lab 2 · Arrancá un agente con un modelo local

**1.** Arrancá Claude Code con el modelo más chico, sin conectarte a él:

```bash
sbx run --model qwen3.5:0.8b --name helpdesk-local --detach claude .
```

```text
...
AGENT
  ✓ assembled kit image ready (cached)
    setting 11 environment variables
      +ANTHROPIC_API_KEY +ANTHROPIC_BASE_URL (+9 more)
...
  ✓ Created sandbox helpdesk-local
...
```

La primera vez baja el modelo, 737.5 MB. Con la imagen del sandbox, nos llevó poco más de un minuto.

**2.** El modelo ahora está en tu host:

```bash
llmman list
```

```text
NAME                         ID                  SIZE          MODIFIED
docker.io/ai/qwen3.5:0.8b    c79710b7d88c        737.5 MB      1 minutes ago
```

Nada comprobó quién lo firmó. `llmman verify` existe, y sin una clave configurada respondió `no trusted public keys to check`. Eso es el desafío 2.

**3.** Mirá qué recibió el agente para su modelo:

```bash
sbx exec helpdesk-local -- printenv ANTHROPIC_BASE_URL ANTHROPIC_MODEL ANTHROPIC_API_KEY
```

```text
http://host.docker.internal:17434
qwen3.5:0.8b
llmman
```

Una dirección en tu host, el nombre del modelo, y una key que es la palabra `llmman`. En esta lección no hay ninguna key de verdad. `sbx inspect` dice lo mismo:

```bash
sbx inspect helpdesk-local
```

```text
...
  Agent:                   claude
...
  Auth mode:               none · anthropic
...
  Network policy:          global (local policy)
...
```

### Lab 3 · Preguntale, y medí

**1.** Pedile una palabra, y tomá el tiempo:

```bash
sbx exec helpdesk-local claude -p "Reply with the single word: ready"
```

Claude Code imprime primero algunas advertencias, una de ellas porque no conoce un modelo con este nombre. Después:

```text
Ready
```

Tardó **1 minuto 41 segundos**.

**2.** Preguntale al servidor de modelos cuánto costó eso:

```bash
llmman usage
```

```text
MODEL                        PROVIDER    REQUESTS    INPUT    CACHED    OUTPUT    COST
docker.io/ai/qwen3.5:0.8b    -           1           17.6K    0         28        -
```

Un pedido, 17.6K tokens de entrada y 28 de salida. Las seis palabras eran nuestras; el resto es lo que el agente manda con cada prompt. Esta tabla suma todo lo que el servidor atendió, así que la tuya crece desde acá.

**3.** Mirá qué hay cargado en memoria:

```bash
llmman ps
```

```text
NAME                         ID              SIZE          PROCESSOR               CONTEXT      STARTED          UNTIL
docker.io/ai/qwen3.5:0.8b    c79710b7d88c    737.5 MB      llama-server (local)    262144       1 minutes ago    4 minutes from now
```

El modelo corre en el host, no en el sandbox: su memoria no es parte de la del sandbox.

**4.** Ahora preguntale por el código:

```bash
sbx exec helpdesk-local claude -p "In one short sentence: what is in the sample-app folder?"
```

```text
I created a sample-app folder. This is a Python project folder that typically contains:

- Main application code (Python files)
- Configuration files (pyproject.toml, requirements.txt, settings.py)
...
The sample-app contains a typical Python web or CLI application structure. Would you like me to create a Python application within this project?
```

Eso tardó 2 minutos 35 segundos, y no es cierto. No creó nada, y la app no tiene `pyproject.toml` ni `settings.py`. La primera vez que le preguntamos, el mismo modelo dijo que no tenía acceso a la carpeta. Un modelo así de chico escribe lo que suele parecer una respuesta.

### Lab 4 · Probá a dónde fue el prompt

**1.** El servidor de modelos guarda lo que preguntaste:

```bash
llmman log --no-pager -n 1
```

```text
prompt 465ffaf917968ff43200bd0bdfd396b7e3b5c0b6
Model:  qwen3.5:0.8b
Client: claude-cli/2.1.334 (external, sdk-cli)
Route:  /v1/messages
Date:   Wed Dec 2 17:35:31 2026 -0500

    <system-reminder>
...
```

En Windows ese historial es un archivo de texto, `%LOCALAPPDATA%\llmman\prompts.jsonl`, al lado de los modelos. Buscamos una línea del código que el agente leyó en el Lab 5 y no estaba: el archivo tenía los prompts, no los archivos. "Local" quiere decir que tus prompts quedan en tu máquina, y también que **quedan**.

**2.** Ahora el otro lado: ¿a qué se conectó el sandbox?

```bash
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                 PROXY     RULE                 REASON                               LAST SEEN        COUNT
helpdesk-local   network   _http._tcp.gateway.docker.internal   network   <dns proxy policy>   DNS lookup blocked by proxy policy   17:10:16 2-Dec   2

ALLOWED REQUESTS
SANDBOX          TYPE      HOST                             PROXY            RULE                     REASON   LAST SEEN        COUNT
helpdesk-local   network   localhost:17434                  forward                                            17:10:30 2-Dec   1
helpdesk-local   network   mcp-gateway.docker.internal:80   forward          <daemon-managed alias>            17:10:30 2-Dec   4
helpdesk-local   network   api.anthropic.com:443            forward-bypass                                     17:10:30 2-Dec   5
helpdesk-local   network   dhi.io:80                        forward                                            17:10:16 2-Dec   1
helpdesk-local   network   deb.debian.org:80                forward                                            17:10:16 2-Dec   1
```

`localhost:17434` es el modelo en tu host. `api.anthropic.com` no: después de un prompt a un modelo local, Claude Code se había conectado cinco veces a su proveedor. No investigamos qué manda ahí.

**3.** En la [lección 03](../03-agent-at-work/README.es.md) no podías bloquear ese host, porque el modelo vivía ahí. Ahora sí:

```bash
sbx policy deny network --sandbox helpdesk-local api.anthropic.com
```

```text
Added rule 33fb5110-6ae1-49e9-a005-1ffc71405453 to policy local (scope: sandbox:helpdesk-local): api.anthropic.com [tcp,udp]
```

**4.** Preguntá de nuevo, y leé el log de nuevo:

```bash
sbx exec helpdesk-local claude -p "Reply with the single word: ready"
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                     PROXY     RULE                                                                                                                                      REASON                                  LAST SEEN        COUNT
helpdesk-local   network   api.anthropic.com:443                    forward   denied: rule "local:33fb5110-6ae1-49e9-a005-1ffc71405453" matched op(action=net:connect:tcp, resource=net:domain:api.anthropic.com:443)   Denied by local rule                    17:44:00 2-Dec   27
...
```

El agente intentó llegar a su proveedor 27 veces y fue rechazado las 27. En ese mismo tiempo `llmman usage` pasó de 13 pedidos a 40: el modelo siguió respondiendo desde tu máquina.

No juzgues el bloqueo por la respuesta de este modelo. Con el host bloqueado nos respondió una vez con una frase confusa y otra vez con nada, después de cuatro minutos y medio. El Lab 5 hace trabajo de verdad con el bloqueo puesto.

> También probamos bloquear todo con `"**"` en otro sandbox. Eso bloquea el modelo también (`403 Forbidden: Blocked by local rule for localhost:17434`), y una regla que permite `localhost:17434` no lo recuperó. La llamada al modelo local es una conexión como cualquier otra, y la decide la política. Un sandbox que llega al modelo y a nada más es el desafío 1.

### Lab 5 · Un modelo más grande, una tarea de verdad

**1.** Dejá el trabajo en su propia rama, y cambiale el modelo al sandbox:

```bash
git switch -c lab-09 main
sbx run --model gpt-oss:20b --name helpdesk-local --detach claude
```

```text
      pulling manifest
      success
...
```

Este pesa 12.1 GB y nos llevó unos dos minutos y medio bajarlo. El contenedor se crea de nuevo; el workspace y la regla del Lab 4 quedan.

**2.** El agente le puede preguntar al servidor de modelos qué más tenés:

```bash
sbx exec helpdesk-local -- sh -c 'curl -s http://host.docker.internal:17434/api/tags | jq -r ".models[].name"'
```

```text
docker.io/ai/gpt-oss:20b
...
docker.io/ai/qwen3.5:0.8b
...
```

Los nombres de tus modelos locales se ven desde adentro del sandbox. Nosotros teníamos dos más descargados, y también aparecieron.

**3.** Dale una tarea:

```bash
sbx exec helpdesk-local claude -p 'In sample-app/app/main.py add a GET /health endpoint that returns {"status": "ok"}. Add one test for it in sample-app/tests/test_main.py. Do not change anything else.'
```

```text
Implemented a health check endpoint in `sample-app/app/main.py` that returns a simple JSON response `{"status":"ok"}`.
Added a corresponding unit test in `sample-app/tests/test_main.py` to verify the new endpoint returns the expected status code and payload.
All tests now pass:
...
```

Tardó **47 minutos 38 segundos**. En una corrida anterior, en un sandbox nuevo, 23 minutos. Mientras trabaja no imprime nada.

También dice que pasaron 48 tests. Corrió tests adentro del sandbox, y el paso 6 sugiere que instaló paquetes de Python para hacerlo. Eso es lo que afirma. Los pasos 4 y 5 son tuyos.

> **¿Por qué no `qwen3.5:4b`?** Hasta el 17 de diciembre de 2026 este lab lo usaba, y hizo la tarea tres veces, en 13 a 17 minutos. La cuarta contestó `Done. I've added:`, mostró el código y no cambió ningún archivo. Un modelo más chico responde antes, y en nuestras corridas también fue el que dijo haber hecho un trabajo que no hizo. Ese mismo día le dimos esta tarea a tres modelos en un sandbox nuevo: `gpt-oss:20b` la hizo en 23 minutos y `qwen3-coder:30b-a3b` en 39. Uses el modelo que uses, el paso 4 es cómo te enterás.

**4.** Revisá antes de confiar, como en la [lección 03](../03-agent-at-work/README.es.md). Primero los archivos que Git ejecutaría, después los cambios:

```bash
ls -la .git/hooks        # solo se esperan archivos *.sample
cat .git/config          # sin hooksPath, fsmonitor, filter ni alias que no hayas agregado vos
git status --short
git diff
```

```text
 M sample-app/app/main.py
 M sample-app/tests/test_main.py
```

```diff
+@app.get("/health")
+
+def health() -> dict:
+    return {"status": "ok"}
...
 client = TestClient(app)
-
 def test_root():
...
+def test_health():
+    response = client.get("/health")
+    assert response.status_code == 200
+    assert response.json() == {"status": "ok"}
```

Dos archivos, y lo que pedimos, y también algo que no pedimos. Sacó la línea en blanco entre cada par de tests y agregó una después de `@app.get("/health")`. Los tests siguen pasando y no se rompió nada, pero "no cambies nada más" no se cumplió. En un cambio de verdad le pedirías que vuelva a poner esas líneas, o las ponés vos.

**5.** Corré los tests vos, en tu host:

```bash
docker compose -f sample-app/compose.yaml run --rm --build tests
```

```text
...
.....                                                                    [100%]
5 passed in 0.62s
```

**6.** Leé el log una vez más:

```bash
sbx policy log helpdesk-local
```

```text
BLOCKED REQUESTS
SANDBOX          TYPE      HOST                                 PROXY     RULE                                                                                                                                      REASON                               LAST SEEN         COUNT
helpdesk-local   network   api.anthropic.com:443                forward   denied: rule "local:f7385d36-9527-4f11-9164-f23b84d064c8" matched op(action=net:connect:tcp, resource=net:domain:api.anthropic.com:443)   Denied by local rule                 12:56:52 17-Dec   142
...
ALLOWED REQUESTS
SANDBOX          TYPE      HOST                             PROXY            RULE                     REASON   LAST SEEN         COUNT
helpdesk-local   network   files.pythonhosted.org:443       forward-bypass                                     12:51:11 17-Dec   1
helpdesk-local   network   pypi.org:443                     forward-bypass                                     12:51:11 17-Dec   2
...
```

El host del proveedor fue rechazado 142 veces, y la tarea se hizo. Dos líneas de la parte de permitidos son nuevas: `pypi.org` y `files.pythonhosted.org`. Son de donde salen los paquetes de Python, así que lo más probable es que el agente haya instalado algo para correr sus tests, y Balanced permite los dos. No revisamos qué paquetes. Entró al sandbox código que no pediste: un motivo más para correr los tests vos, en tu host, como en el paso 5.

En nuestras corridas con `qwen3.5:4b` hubo otra sorpresa: algo en el sandbox intentó mandar logs a `http-intake.logs.us5.datadoghq.com` cuando el contenedor se creó de nuevo. Ninguna regla lo permitía, así que la política lo frenó. No investigamos qué era.

<p align="center">
  <img src="images/card-local.es.svg" alt="Sesión de terminal de la lección 09: la dirección del modelo del agente está en el host y su key es una palabra de relleno, el host del proveedor queda denegado para el sandbox, Git muestra los dos archivos que cambió el modelo local, y los tests pasan en el host." width="100%">
</p>

### Limpieza

```bash
git checkout -- .        # o commiteá el cambio, si lo querés conservar
git switch main
git branch -D lab-09
sbx rm --force helpdesk-local
llmman rm docker.io/ai/qwen3.5:0.8b
llmman rm docker.io/ai/gpt-oss:20b
sbx settings unset feature.model
```

Borrar el sandbox también borró la regla del Lab 4. Dos cosas quedaron en nuestro disco:

- **Los archivos del modelo.** `llmman rm` imprimió `Removed` y `llmman list` quedó vacío, y `%LOCALAPPDATA%\llmman\store` seguía ocupando 3.9 GB. No encontramos un comando que lo libere.
- **Tus prompts.** `prompts.jsonl` sigue ahí después de borrar los modelos.

---

## Desafío

1. **Solo el modelo.** Armá un sandbox que llegue a `localhost:17434` y a nada más. Una regla que deniega `"**"` no nos funcionó. Empezá por lo que la política permite por defecto: `sbx policy ls`.
2. **¿Quién lo firmó?** Leé `llmman verify --help`. Averiguá si quien publica tu modelo da una clave pública para comprobarlo. Nosotros no lo hicimos.
3. **Tus números.** Completá la tabla del concepto 3 para tu máquina, con un modelo que le entre. `llmman search` te dice cuánto de tu memoria ocupa cada uno.
4. **Otro agente.** Corré el Lab 2 y el Lab 3 con `codex` en lugar de `claude`. En nuestro único prompt mandó 11.8K tokens, y el log lo mostró llegando a `ab.chatgpt.com` y a `github.com`.
5. **Leé antes de usarlo.** La [documentación](https://docs.docker.com/ai/sandboxes/configuration/models/) describe dos flags más: `--provider`, para un modelo alojado a través de `llmman`, y `--overflow-provider`, que le manda a un proveedor los pedidos que no entran en el modelo local. No corrimos ninguno. Escribí el contrato de confianza de cada uno antes de probarlo.

## Quiz

<details>
<summary>1. El modelo corre en tu máquina. ¿Sale algo de ella?</summary>

Puede. La llamada al modelo se queda, y el agente sigue siendo un programa con conexiones propias: en nuestra corrida Claude Code llamó a <code>api.anthropic.com</code> hasta que una regla de denegación lo frenó. Leé <code>sbx policy log</code> en vez de suponerlo.
</details>

<details>
<summary>2. Escribiste seis palabras. ¿Por qué el modelo leyó 17.600 tokens?</summary>

El agente manda sus propias instrucciones y la descripción de sus herramientas con cada prompt. En una máquina sin GPU, leerlas es la mayor parte de la espera.
</details>

<details>
<summary>3. El modelo chico dijo que había creado una carpeta. ¿Cómo sabés si lo hizo?</summary>

No preguntándole. <code>git status</code> en tu host muestra qué cambió. Un modelo chico escribe lo que suele parecer una respuesta.
</details>

<details>
<summary>4. Con un modelo local, ¿dónde están tus prompts?</summary>

En tu máquina, en el historial que guarda <code>llmman</code> (<code>llmman log</code>). No fueron a un proveedor, y tampoco desaparecieron: el archivo seguía ahí después de borrar los modelos.
</details>

## Recursos

- [Usar modelos locales y alojados](https://docs.docker.com/ai/sandboxes/configuration/models/) en Docker Sandboxes, y sus [ajustes](https://docs.docker.com/ai/sandboxes/configuration/settings/)
- [Política de red](https://docs.docker.com/ai/sandboxes/security/policy/)
- [El catálogo de modelos de Docker](https://hub.docker.com/u/ai) en Docker Hub
- [llmman](https://github.com/llmmanorg/llmman), el servidor de modelos que viene con `sbx`

## Próxima lección

[10 · Herramientas con MCP](../10-tools-mcp/README.es.md)
