# 12 · Tu app con un modelo local *(extra)*

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 12: Tu app con un modelo local. Vas a: darle a la app de ejemplo un modelo en tu máquina con Compose, y comprobar quién más lo puede llamar." width="100%">
</p>

> ~45 minutos · Docker Desktop con Docker Model Runner, Compose 2.38 o posterior · 5 GB de disco libre, y 12 GB más para el Lab 6 · Sin API key y sin cuenta para el modelo
>
> **Una lección extra, después del capstone.** Las lecciones 00 a 11 tratan del agente. Esta trata de tu app: el agente de la [lección 09](../09-local-models/README.es.md) corrió con un modelo local; acá lo hace la app HelpDesk. Corrida de verdad en Windows 11 con Docker Desktop 4.103.0, Docker Model Runner 1.2.11 y Compose 5.8.1, el 17 de diciembre de 2026, en una máquina con 8 hilos de CPU, 32 GB de memoria y **sin GPU**. Las salidas de abajo son de esa corrida, recortadas donde ves `...`. Tus tiempos van a ser otros. Todavía no se corrió en macOS ni en Linux: mirá [qué está probado](../docs/lab-validation.md).

> **¿Tenés solo 5 minutos?** Leé el [concepto 2](#2-elegí-el-modelo-para-el-trabajo-no-el-más-grande): el modelo que hizo la tarea del agente en la lección 09 tardó acá 14 a 18 segundos por respuesta, y uno de un tercio de su tamaño tardó 2 a 4. Después leé el [Lab 5](#lab-5--cualquier-contenedor-puede-llamar-al-modelo-y-el-modelo-guarda-los-prompts): cualquier contenedor de tu máquina puede llamar al modelo, sin key.

## Introducción

En la lección 09 el agente corrió con un modelo en tu máquina. La app sobre la que trabajaba seguía respondiendo por palabras clave: con una palabra en común alcanza, así que "What is your phone number?" recibía la respuesta sobre cómo cambiar tu email.

Acá la que responde con un modelo local es la app. Docker Model Runner sirve el modelo, Compose se lo conecta a la app, y nada necesita una key. Medimos lo que cuesta en una máquina sin GPU, elegimos el modelo para el trabajo, y comprobamos quién más llega a él.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En quien publicó los dos archivos de modelo, y en Docker Model Runner, que los sirve. Los modelos están fijados por digest, y nada comprobó una firma | Lab 1, Lab 5 |
| ¿Qué ve la app? | Dos direcciones y dos nombres de modelo, que le da Compose. Ninguna key: no hay. También puede listar todos los modelos de tu máquina | Lab 3, Lab 5 |
| ¿A dónde se conecta? | Al servidor de modelos, y a internet como cualquier contenedor. Los modelos responden desde tu máquina | Lab 3, Lab 5 |
| **¿Qué no protege esto?** | Cualquier contenedor de tu máquina puede llamar al modelo, sin key, le haya dado Compose la dirección o no. El servidor de modelos guarda los prompts. Y un tag en tu almacén de modelos no es el tag de Docker Hub | Lab 5 |

## Objetivos

- Bajar un modelo y correrlo con Docker Model Runner
- Llamarlo desde tu host y desde un contenedor, con la API que tu app ya conoce
- Conectarle un modelo a una app con el elemento `models:` de Compose
- Decidir cuándo no hay que preguntarle al modelo
- Elegir un modelo para el trabajo, y medirlo

---

## Conceptos

### 1. Docker Model Runner sirve el modelo, Compose se lo da a tu app

Docker Model Runner es parte de Docker Desktop. Baja modelos de Docker Hub como imágenes, y los sirve con llama.cpp, en tu CPU o en tu GPU. Habla la API de OpenAI, así que la mayoría del código de una app solo necesita una dirección y un nombre de modelo.

```mermaid
flowchart LR
    subgraph C["Proyecto de Compose"]
        A["answers<br/>el servicio HelpDesk"]
    end
    subgraph H["Tu máquina"]
        R["Docker Model Runner<br/>llama.cpp"]
        E["embeddinggemma-2"]
        G["gemma4"]
    end
    O["Cualquier otro contenedor"]
    A -->|"LLM_URL, EMBED_URL"| R
    R --> E
    R --> G
    O -.->|"sin key"| R
```

`sbx` en la lección 09 vino con su propio servidor de modelos, `llmman`. No comparten archivos: un modelo que bajó uno, el otro lo baja de nuevo.

### 2. Elegí el modelo para el trabajo, no el más grande

Un agente le manda al modelo sus instrucciones y sus herramientas con cada prompt: 17.600 tokens en la lección 09. Necesita un modelo que las siga. Esta app manda una FAQ y una pregunta: unos 300 tokens. Un modelo chico alcanza, y es mucho más rápido.

| Lo que medimos (8 hilos de CPU, sin GPU) | `gemma4:e2b-qat` | `gpt-oss:20b` |
|---|---|---|
| Descarga | 3,61 GB, 57 s | 12,11 GB, 3 min 26 s |
| Primera respuesta, cargando el modelo | 20 s | 153 s |
| Las siguientes | 2 a 4 s | 14 a 18 s |
| ¿Las mismas respuestas? | sí | sí, con otras palabras |

`gpt-oss:20b` es el modelo que hizo la tarea del agente en la lección 09. Acá dio las mismas respuestas, unas cinco veces más lento.

### 3. No le preguntes al modelo lo que no puede saber

La app primero convierte la pregunta en números con un modelo de embeddings, y busca la FAQ más cercana. Si hasta la más cercana está demasiado lejos, la app dice que no sabe, y al modelo de chat no se le pregunta nada. Esa respuesta no tarda, y no puede inventar nada.

La línea entre "suficientemente cerca" y "demasiado lejos" es un número que se mide, no que se adivina. El Lab 4 lo mide.

### 4. Apagá el razonamiento para respuestas cortas

Muchos modelos nuevos escriben un razonamiento oculto antes de la respuesta. Para responder con una FAQ eso es solo espera. La app lo apaga, y el Lab 2 muestra la diferencia.

### ¿Cuándo es la opción correcta un modelo local para una app?

| Lo es, cuando | No lo es, cuando |
|---|---|
| Las preguntas o los datos no pueden llegar a un proveedor | Necesitás la mejor respuesta que existe |
| Alcanza con una respuesta corta sobre un contexto corto | Cada respuesta tiene que llegar en menos de un segundo en cualquier laptop |
| No querés una factura por pregunta | La máquina que corre la app tiene poca memoria |

---

## Práctica

> Antes de empezar: Docker Desktop corriendo, con **Enable Docker Model Runner** activado (Settings, pestaña AI), y **Enable host-side TCP support** activado para el Lab 2. Corré todo desde la **raíz del repositorio**.

### Lab 1 · Bajá un modelo y hablale

**1.** Comprobá que Model Runner está:

```bash
docker model status
```

```text
Docker Model Runner is running

BACKEND    STATUS         DETAILS
llama.cpp  Running        llama.cpp v1.0.0-cpu (sha256:d2980708376c87d97b70fc145b08e4611df564ddb0259b1883648afe4bbb48e8) unknown
...
```

`cpu` es la versión de llama.cpp: esta máquina no tiene GPU. En una instalación nueva el backend dice `Not Installed`, y Model Runner lo instala con el primer pedido.

**2.** Bajá el modelo de chat:

```bash
docker model pull ai/gemma4:e2b-qat
```

```text
...
Model pulled successfully
```

3,61 GB, en 57 segundos para nosotros. `e2b` es el tamaño más chico de Gemma 4, y `qat` quiere decir que lo entrenaron para achicarlo a 4 bits.

**3.** Listá lo que tenés:

```bash
docker model ls
```

```text
MODEL NAME        PARAMETERS  QUANTIZATION  ARCHITECTURE  MODEL ID      CREATED       CONTEXT  SIZE
...
gemma4:e2b-qat                                            6cc1cac5af40  56 years ago
...
```

Las columnas vacías y "56 years ago" son lo que la versión 1.2.11 imprimió para todos los modelos que bajamos. Guardá el `MODEL ID`: es el comienzo del digest que fija el Lab 3.

**4.** Pedile una palabra:

```bash
docker model run ai/gemma4:e2b-qat "Reply with the single word: ready"
```

```text
Thinking:
Thinking Process:

1.  **Analyze the Request:** The user instructed me to reply with the single word: "ready".
...
--

ready
```

31 segundos, casi todos cargando el modelo. Antes de la palabra, el modelo escribió un plan para decirla. El Lab 2 lo apaga.

### Lab 2 · Llamá al modelo como a la API de OpenAI, y apagá el razonamiento

**1.** Model Runner responde en `localhost:12434` con la API de OpenAI:

```bash
curl -s http://localhost:12434/engines/v1/models
```

```text
{"object":"list","data":[...,{"id":"docker.io/ai/gemma4:e2b-qat","object":"model","created":0,"owned_by":"docker","dmr":{}}]}
```

La lista tiene todos los modelos que bajaste. En nuestra máquina el puerto escuchaba solo en `127.0.0.1`.

**2.** Pedí la misma palabra por la API:

```bash
curl -s http://localhost:12434/engines/v1/chat/completions -H 'Content-Type: application/json' -d '{"model": "ai/gemma4:e2b-qat", "messages": [{"role": "user", "content": "Reply with the single word: ready"}]}'
```

```text
{"choices":[{"finish_reason":"stop","index":0,"message":{"role":"assistant","content":"ready","reasoning_content":"Thinking Process:\n\n1.  **Analyze the Request:** ...
```

`reasoning_content` es el plan, que llega al lado de la respuesta. Corrélo varias veces: en nuestras corridas, dos de cuatro no escribieron plan (2 tokens) y dos sí (86 y 89 tokens).

**3.** Ahora con el razonamiento apagado:

```bash
curl -s http://localhost:12434/engines/v1/chat/completions -H 'Content-Type: application/json' -d '{"model": "ai/gemma4:e2b-qat", "messages": [{"role": "user", "content": "Reply with the single word: ready"}], "chat_template_kwargs": {"enable_thinking": false}}'
```

```text
{"choices":[{"finish_reason":"stop","index":0,"message":{"role":"assistant","content":"ready"}}],...,"usage":{"completion_tokens":2,"prompt_tokens":16,"total_tokens":18,...
```

Dos tokens, todas las veces que probamos. En nuestras primeras pruebas, con las preguntas de la FAQ del Lab 3, esto bajó una respuesta de 13 a 16 segundos a 3 a 8; el servicio terminado respondió en 2 a 4 ([concepto 2](#2-elegí-el-modelo-para-el-trabajo-no-el-más-grande)). `chat_template_kwargs` se le pasa a la plantilla del modelo; `gpt-oss:20b` lo ignoró en nuestras corridas.

### Lab 3 · Dale un modelo a la app HelpDesk con `models:`

El servicio está en [`code/`](code/): [`server.py`](code/server.py) (solo biblioteca estándar), su [`Dockerfile`](code/Dockerfile) y [`compose.yaml`](code/compose.yaml). Las FAQs son las de la app de ejemplo.

**1.** Leé el final de `compose.yaml`:

```yaml
models:
  chat:
    model: ai/gemma4@sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241
  embed:
    model: ai/embeddinggemma-2@sha256:8154244a79535558564d4621eb028a2a0088000eb020a98c48151a245ddde481
```

Dos modelos, fijados por digest como la imagen base en la [lección 08](../08-the-image/README.es.md). El servicio pide los dos bajo `models:`, y dice en qué variables quiere sus direcciones.

**2.** Arrancalo:

```bash
docker compose -f 12-app-local-model/code/compose.yaml up -d --build --wait
```

```text
...
 Container helpdesk-answers-answers-1 Healthy
```

Si faltan los modelos, Compose los baja antes de arrancar el contenedor. `--wait` vuelve cuando el puerto responde.

**3.** Mirá qué recibió el servicio:

```bash
docker compose -f 12-app-local-model/code/compose.yaml exec answers printenv LLM_URL LLM_MODEL EMBED_URL EMBED_MODEL
```

```text
http://model-runner.docker.internal/v1/
ai/gemma4@sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241
http://model-runner.docker.internal/v1/
ai/embeddinggemma-2@sha256:8154244a79535558564d4621eb028a2a0088000eb020a98c48151a245ddde481
```

Una dirección y un nombre de modelo, dos veces. Ninguna key.

**4.** Hacele la pregunta que la búsqueda por palabras respondía mal, y dos más:

```bash
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=What%20is%20your%20phone%20number"
curl -s "http://127.0.0.1:8080/ask?q=C%C3%B3mo%20cambio%20mi%20contrase%C3%B1a"
```

```text
{"question": "I forgot my password", "score": 0.82, "answer": "Go to Settings > Security and click 'Reset password'. You will receive an email with a link that is valid for 30 minutes.", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
{"question": "What is your phone number", "score": 0.68, "answer": "Sorry, I don't know that one yet. A human will follow up.", "source": null, "model": null}
{"question": "Cómo cambio mi contraseña", "score": 0.78, "answer": "Para cambiar tu contraseña, ve a Configuración > Seguridad y haz clic en 'Restablecer contraseña'. ...", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
```

La primera tardó 20 segundos, cargando los dos modelos; la misma pregunta otra vez tardó 2. El teléfono recibió "no sé" en menos de un segundo, sin preguntarle a ningún modelo (`"model": null`). La pregunta en español se respondió en español, con una FAQ en inglés.

### Lab 4 · Elegí cuándo la app dice "no sé"

**1.** `score` es qué tan cerca estaba la FAQ más cercana. Hacé dos preguntas que la FAQ responde, con otras palabras, y dos que no:

```bash
curl -s "http://127.0.0.1:8080/ask?q=can%20I%20get%20a%20refund"
curl -s "http://127.0.0.1:8080/ask?q=how%20do%20I%20download%20everything%20you%20have%20about%20me"
curl -s "http://127.0.0.1:8080/ask?q=Can%20I%20delete%20my%20account"
curl -s "http://127.0.0.1:8080/ask?q=Is%20there%20a%20dark%20mode"
```

```text
{"question": "can I get a refund", "score": 0.79, ..., "source": "refund-policy", ...}
{"question": "how do I download everything you have about me", "score": 0.77, ..., "source": "export-data", ...}
{"question": "Can I delete my account", "score": 0.72, "answer": "Sorry, I don't know that one yet. ...", "source": null, "model": null}
{"question": "Is there a dark mode", "score": 0.7, "answer": "Sorry, I don't know that one yet. ...", "source": null, "model": null}
```

La línea del servicio es `0.76`. La elegimos con dieciséis preguntas: las diez que la FAQ responde dieron 0,77 a 0,88, y las seis que no, 0,67 a 0,75. La distancia es chica. Otras FAQs, u otro modelo de embeddings, necesitan su propia medición.

**2.** Bajá la línea, y preguntá de nuevo:

```bash
THRESHOLD=0.70 docker compose -f 12-app-local-model/code/compose.yaml up -d --wait
curl -s "http://127.0.0.1:8080/ask?q=Can%20I%20delete%20my%20account"
```

```text
{"question": "Can I delete my account", "score": 0.72, "answer": "I do not know.", "source": "reset-password", "model": "ai/gemma4@sha256:6cc1..."}
```

El modelo recibió la FAQ de contraseñas, y dijo que no sabía. Bien. Pero la respuesta igual dice `"source": "reset-password"`: un programa que confíe en ese campo le mandaría al usuario la página equivocada. La línea evitaba eso, y se ahorraba una llamada al modelo.

**3.** Volvé a poner la línea:

```bash
docker compose -f 12-app-local-model/code/compose.yaml up -d --wait
```

### Lab 5 · Cualquier contenedor puede llamar al modelo, y el modelo guarda los prompts

**1.** El servidor de modelos guarda lo que le preguntaron:

```bash
docker model requests --model ai/gemma4:e2b-qat
```

```text
[{"count":6,"model":"sha256:6cc1cac5af40...","config":{},"records":[{...,"url":"/engines/v1/chat/completions","request":"{\"chat_template_kwargs\":{\"enable_thinking\":false},\"messages\":[{\"content\":\"You are a helpdesk assistant. ...
```

Cada prompt y cada respuesta, con la FAQ que fue con ellos. En nuestra máquina la lista estaba vacía a la mañana siguiente, después de un día de pedidos. No encontramos dónde se guarda, ni un ajuste para eso.

**2.** Ahora un contenedor al que Compose no le dio nada:

```bash
docker run --rm curlimages/curl:8.17.0 -s http://model-runner.docker.internal/engines/v1/models
```

```text
{"object":"list","data":[{"id":"docker.io/ai/granite4.2:3b",...},{"id":"docker.io/ai/embeddinggemma-2:latest",...},{"id":"docker.io/ai/gpt-oss:20b",...},{"id":"docker.io/ai/gemma4:e2b-qat",...}]}
```

Lista todos los modelos, y puede llamar a cualquiera. `models:` en Compose reparte una dirección; no decide quién la puede usar. Cualquier imagen que corras, de cualquier lección, puede usar tus modelos y tu CPU, sin key.

> También probamos una red de Compose con `internal: true`, para darle al servicio el modelo y nada de internet. Perdió el modelo también: la dirección no respondió. Ese es el desafío 1.

**3.** Por último, mirá los tags de tu almacén:

```bash
docker model inspect ai/gemma4:e2b-qat
```

```text
{
    "id": "sha256:6cc1cac5af40f8196143b8732a663ec9373ad6bfc2a093346a9c271c4d62c241",
    "tags": [
        "docker.io/ai/gemma4:e2b-qat",
        "docker.io/ai/gemma4:latest"
    ],
...
```

Antes del Lab 3 este modelo tenía un tag. Bajarlo por digest le sumó `gemma4:latest`. En Docker Hub, `ai/gemma4:latest` era ese día otro modelo (digest `sha256:0223c5ed...`, 7,3 GB). En tu máquina, `ai/gemma4:latest` ahora quiere decir el chico. Lo confiable es el digest de `compose.yaml`, como en la lección 08.

### Lab 6 · Un modelo más grande: cinco veces más lento, respuestas no mejores

**1.** [`compose.bigger.yaml`](code/compose.bigger.yaml) cambia el modelo de chat por `gpt-oss:20b`, el modelo del agente de la lección 09. Arrancá el servicio con él:

```bash
docker compose -f 12-app-local-model/code/compose.yaml -f 12-app-local-model/code/compose.bigger.yaml up -d --wait
```

Compose baja primero 12,11 GB, aunque hayas bajado `gpt-oss:20b` con `llmman` en la lección 09 (no comparten archivos): 3 minutos 26 segundos para nosotros.

**2.** Hacé las mismas preguntas:

```bash
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=I%20forgot%20my%20password"
curl -s "http://127.0.0.1:8080/ask?q=can%20I%20get%20a%20refund"
```

```text
{"question": "I forgot my password", "score": 0.82, "answer": "Go to Settings > Security and click “Reset password.” You’ll receive an email with a link that is valid for 30 minutes.", "source": "reset-password", "model": "ai/gpt-oss@sha256:008c..."}
...
{"question": "can I get a refund", "score": 0.79, "answer": "You can request a full refund within 14 days of purchase from Billing > Invoices > Request refund.", "source": "refund-policy", "model": "ai/gpt-oss@sha256:008c..."}
```

153 segundos la primera, después 14 y 18. Los mismos datos que `gemma4`, con tipografía más linda. Para este trabajo el modelo más grande no sumó nada.

**3.** Mirá qué hay en memoria ahora:

```bash
docker model ps
```

```text
MODEL NAME                                                                                BACKEND    MODE        UNTIL
gemma4@sha256:6cc1cac5af40...                                                             llama.cpp  completion  About a minute from now
embeddinggemma-2@sha256:8154244a7953...                                                   llama.cpp  completion  About a minute from now
embeddinggemma-2@sha256:8154244a7953...                                                   llama.cpp  embedding   4 minutes from now
gpt-oss@sha256:008cd4c511a1...                                                            llama.cpp  completion  4 minutes from now
```

Los modelos quedan cargados unos minutos después de su último pedido. El modelo de embeddings se cargó dos veces, una en un modo que nunca atendió. No encontramos por qué.

### Limpieza

```bash
docker compose -f 12-app-local-model/code/compose.yaml down
docker model unload --all
docker model rm ai/gpt-oss:latest
```

Un modelo bajado por digest recibe la etiqueta `latest` (Lab 5), así que ese es el nombre que hay que borrar. Si además bajaste `ai/gpt-oss:20b` vos, borrá también esa etiqueta. `docker model ls` ya no debería mostrar `gpt-oss`.

Quedate con `gemma4` y `embeddinggemma-2` si vas a hacer los desafíos. `docker model df` no es una buena guía de lo que queda: dijo 38,50 GB cuando la carpeta de modelos ocupaba 18 GB.

---

## Desafío

1. **El modelo y nada más.** Dale al servicio el modelo y nada de internet. Una red `internal: true` nos cortó las dos cosas. Empezá por cómo se llega a la dirección `model-runner.docker.internal`.
2. **Un `source` honesto.** En el Lab 4, paso 2, la respuesta dijo "no sé" y `source` igual nombró una FAQ. Cambiá [`server.py`](code/server.py) para que no pueda pasar, y agregá un test en [`test_server.py`](code/test_server.py) que falle antes de tu cambio.
3. **Tu línea.** Agregá cinco FAQs a una copia de `faqs.json`, y cinco preguntas para cada una. Medí los puntajes como en el Lab 4, y elegí tu propio `THRESHOLD`.
4. **Otro modelo chico.** Corré el Lab 3 con `ai/granite4.2:3b`. En nuestra medición dio casi las mismas respuestas, y escribió a la mitad de la velocidad de `gemma4`.

## Quiz

<details>
<summary>1. Compose le dio al servicio un modelo sin key. ¿Quién más puede usar ese modelo?</summary>

Cualquier contenedor de tu máquina, por <code>model-runner.docker.internal</code>, y cualquier programa de tu máquina por <code>localhost:12434</code> si el TCP del host está activado. <code>models:</code> reparte una dirección; no es un control de acceso.
</details>

<details>
<summary>2. ¿Por qué la app mira un número antes de preguntarle al modelo de chat?</summary>

Para no preguntarle a un modelo lo que la FAQ no puede responder. Debajo de la línea la respuesta es "no sé", al instante, sin llamar al modelo y sin un <code>source</code> que confunda a nadie.
</details>

<details>
<summary>3. La lección 09 necesitó un modelo de 20b. ¿Por qué acá alcanza con uno chico?</summary>

El agente mandaba 17.600 tokens de instrucciones y herramientas, y tenía que seguirlas. La app manda una FAQ y una pregunta. Elegí el modelo para el trabajo, y medilo.
</details>

<details>
<summary>4. Tu almacén dice <code>ai/gemma4:latest</code>. ¿Es lo que Docker Hub llama latest?</summary>

No necesariamente. Bajar por digest etiquetó el modelo chico como <code>latest</code> en nuestra máquina, mientras que el <code>latest</code> de Docker Hub era otro modelo. Confiá en el digest.
</details>

## Recursos

- [Docker Model Runner](https://docs.docker.com/ai/model-runner/), y su [API](https://docs.docker.com/ai/model-runner/api-reference/)
- [Definir modelos de IA en Compose](https://docs.docker.com/ai/compose/models-and-compose/), y la [referencia de `models`](https://docs.docker.com/reference/compose-file/models/)
- [El catálogo de modelos de Docker](https://hub.docker.com/u/ai) en Docker Hub
- [Gemma 4](https://hub.docker.com/r/ai/gemma4), [EmbeddingGemma 2](https://hub.docker.com/r/ai/embeddinggemma-2) y [gpt-oss](https://hub.docker.com/r/ai/gpt-oss) en Docker Hub

## Volver al curso

[Mapa del curso](../README.es.md#lecciones)
