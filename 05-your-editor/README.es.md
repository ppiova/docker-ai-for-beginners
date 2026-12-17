# 05 · Sandboxes con tu editor: Zed, VS Code + Cline y Aider

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 05: Sandboxes con tu editor. Usar Zed, VS Code + Cline o Aider con un sandbox." width="100%">
</p>

> ~40 minutos · *Experimental* · CLI `sbx` + tu editor · Zed Agent, Cline, Aider

> **¿Tenés solo 5 minutos?** Hacé los pasos 2 a 4 del [Lab 0](#lab-0--prepará-un-sandbox-accesible-por-ssh): `sbx setup ssh`, un sandbox `shell` y `ssh helpdesk-ide.sbx`. Todos los editores de esta lección se conectan así. El paso 1 es para Cline: cuando llegues, hacelo y creá el sandbox de nuevo.

## Introducción

En la [lección 03](../03-agent-at-work/README.es.md) corriste agentes en la terminal. Pero mucha gente vive en su editor, o tiene un agente favorito que no está en la lista de agentes integrados. La buena noticia: **no tenés que elegir entre tus herramientas y un sandbox.**

Hay dos patrones, y esta lección enseña los dos:

1. **Editor afuera, ejecución adentro.** La interfaz del editor queda en tu máquina y se conecta al sandbox por SSH. Archivos, terminales, language servers y extensiones corren **en el sandbox**. Lo vas a hacer con **Zed** y con **VS Code + Cline**.
2. **Agente adentro.** Todo el agente corre en el sandbox. Lo vas a hacer con **Aider** (usando un kit oficial de la comunidad) y con el **CLI de Cline**.

Es una de las preguntas que más se repite entre quienes usan Docker: cómo combinar Sandboxes con Zed, Cline y Aider. Esta lección responde las tres.

> ⚠️ **Lección experimental: tomá los labs como notas de campo.** Corrida en parte el 1 de diciembre de 2026 (Windows 11, `sbx` 0.54.1): SSH; Zed 1.30.2 en modo remoto con el reenvío de puerto; VS Code con Remote-SSH y la extensión de Cline; el CLI de Cline y el kit de Aider. Ese día ningún agente terminó la tarea: nuestro modelo de Azure rechazó los pedidos de Cline y de Aider (mirá los Labs 2 y 3). El 16 de diciembre de 2026 (`sbx` 0.57.0, `gpt-6-luna` de OpenAI) dos agentes sí, cada uno una vez y de forma no interactiva: el CLI de Cline hizo la tarea completa, con los tests con Docker incluidos, y Aider hizo la parte de código (dijo que no podía correr comandos, así que los tests los corrimos nosotros). Todavía sin correr: el Agent Panel de Zed, la extensión de Cline con un modelo, y una sesión interactiva. Mirá [qué está probado](../docs/lab-validation.md).

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En el sandbox para lo que el agente **ejecuta**, y en tu editor para el resto | La tabla de dónde corre cada pieza, más abajo |
| ¿Qué ve el agente? | El repositorio, y tu nombre y email de Git (`sbx` los copia al sandbox). Con Zed, el agente corre en tu host. Con VS Code, las extensiones que corren en el sandbox pueden usar las cuentas de tu editor: GitHub Copilot llamó a su API desde ahí con la nuestra | `sbx exec helpdesk-ide -- printenv OPENAI_API_KEY` muestra un placeholder; `sbx policy log helpdesk-ide` muestra quién llamó a qué |
| ¿A dónde se conecta? | A donde permite la política del sandbox. Balanced bloqueó la telemetría de Cline y de VS Code, las direcciones de metadatos de las nubes, el espejo de Debian y las descargas de extensiones | `sbx policy log helpdesk-ide` |
| **¿Qué no protege esto?** | Tu editor, sus extensiones y sus claves en el host. Los archivos del workspace, como `.vscode/tasks.json` y `.git/` | Revisalos como en la lección 03, paso 4 |

## Objetivos

Al terminar esta lección vas a poder:

- Habilitar el acceso por SSH a los sandboxes y conectarte a `<nombre>.sbx`
- Abrir un sandbox desde **Zed** con desarrollo remoto
- Correr **Cline** en VS Code con Remote-SSH, o como CLI dentro del sandbox
- Correr **Aider** en un sandbox con el kit oficial
- Explicar **dónde vive tu API key** en cada configuración, y usar **custom secrets** para herramientas que la necesitan

---

## Conceptos

### 1. Cómo funciona el SSH a un sandbox

`sbx setup ssh` agrega un bloque administrado a tu `~/.ssh/config` para los hosts `*.sbx`. **No hay servidor SSH, ni puerto abierto, ni clave SSH.** El daemon de `sbx` hace de relay por un socket local y la conexión depende de tu login de Docker.

```mermaid
flowchart LR
    subgraph HOST["Tu máquina"]
        ED["Interfaz del editor<br/>Zed / VS Code"]
        SSH["ssh helpdesk-ide.sbx"]
        D["daemon de sbx<br/>(verifica tu login de Docker)"]
        ED --> SSH -- "ProxyCommand<br/>socket local" --> D
    end
    subgraph VM["Sandbox helpdesk-ide"]
        SRV["Servidor del editor<br/>archivos · terminales · LSP · extensiones"]
        DOCK["daemon de Docker privado"]
        SRV --> DOCK
    end
    D --> SRV
```

Cada sandbox es accesible como **`<nombre-del-sandbox>.sbx`**. Si está frenado, al conectarte arranca.

### 2. ¿Dónde corre cada cosa?

Esta es la tabla más importante de la lección: te dice qué protege el sandbox en cada configuración.

| Configuración | Interfaz | Código, terminal, tests | Llamadas al LLM | Dónde vive la API key |
|---|---|---|---|---|
| **Zed** remoto + Agent Panel | Host | **Sandbox** | **Host** (cliente de Zed) | En Zed, en tu host |
| **VS Code** Remote-SSH + extensión **Cline** | Host | **Sandbox** | **Sandbox** (Cline corre en el extension host remoto) | Placeholder en el sandbox, key real en el proxy del host (custom secret) |
| **CLI de Cline** en un sandbox shell | Ninguna (solo terminal) | **Sandbox** | **Sandbox** | Placeholder en el sandbox, key real en el proxy del host (custom secret) |
| Kit de **Aider** | Ninguna (solo terminal) | **Sandbox** | **Sandbox** | Keychain del host vía `sbx secret set` (lo maneja el kit) |

Dos conclusiones:

- En **todas** las configuraciones, los comandos que corre el agente (instalaciones, scripts, `docker build`) pasan en el sandbox, bajo su política de red. Ese es el riesgo principal que el sandbox elimina.
- Cuando el agente corre **adentro** del sandbox, dale la API key a través del **proxy del host**, nunca pegando la key real dentro del sandbox.

### 3. Custom secrets: el truco para herramientas sin integración

Los agentes integrados y los kits saben recibir credenciales desde el proxy. Para cualquier otra herramienta, usá un **custom secret** *(experimental)*:

```bash
printf '%s' "$OPENAI_API_KEY" | sbx secret set-custom --host api.openai.com --env OPENAI_API_KEY --value-stdin
```

Dentro de los sandboxes, `OPENAI_API_KEY` queda con un **placeholder** del estilo `sbx-cs-…`. Cuando cualquier proceso manda ese placeholder en un header HTTP a `api.openai.com`, el proxy del host lo reemplaza por la key real. Tu herramienta queda contenta porque "existe" una key, y un prompt injection que vuelque las variables de entorno solo se lleva un placeholder inútil.

El proxy reemplaza el placeholder solo en los headers que el secreto cubre: por defecto `Authorization`, `X-Api-Key` y algunos más, o los que nombres con `--header`. En `sbx` 0.57.0, con un secreto inventado, un pedido que llevaba el placeholder en otro header recibió un `403` del proxy, con el comando que agrega ese header. Y un endpoint que devuelve sus headers nos mostró el placeholder, no el valor.

> ⚠️ Pasá el valor por la entrada estándar con `--value-stdin`, como en el ejemplo. El propio `sbx` marca `--value` como menos seguro: la key queda en el historial de la terminal si la escribís a mano, y en los argumentos del proceso aunque venga de una variable.

---

## Práctica

> Requisitos: [lección 03](../03-agent-at-work/README.es.md) hecha, y una API key de OpenAI exportada en la terminal de tu host como `OPENAI_API_KEY` (o adaptá el proveedor).

### Lab 0 · Prepará un sandbox accesible por SSH

**1.** Guardá tu key como custom secret **antes** de crear el sandbox (Cline la va a usar):

```bash
printf '%s' "$OPENAI_API_KEY" | sbx secret set-custom --host api.openai.com --env OPENAI_API_KEY --value-stdin
```

El comando muestra el **placeholder** generado. Los sandboxes nuevos lo reciben como `OPENAI_API_KEY`. (Los que ya existen, no. Recrealos o pasalo con `sbx run -e`.)

**2.** Habilitá el acceso por SSH (una vez por máquina, y de nuevo después de actualizar `sbx` a 0.54):

```bash
sbx setup ssh
```

Escribe un bloque entre `# >>> Docker Sandboxes (managed: default) >>>` y su línea de cierre, en `~/.ssh/config` (en Windows, `%USERPROFILE%\.ssh\config`, que crea si no existe). `sbx setup ssh remove` lo saca.

**3.** Desde la **raíz del repositorio**, arrancá una rama limpia y creá un sandbox `shell` para el repo:

```bash
git switch -c lab-05 main
sbx create --name helpdesk-ide shell .
```

**4.** Probá la conexión:

```bash
ssh helpdesk-ide.sbx
pwd        # la misma ruta absoluta que el repo en tu host
exit
```

> ⚠️ El sandbox monta tu repositorio con escritura, incluido `.git/`. Revisá `.git/hooks` y `.git/config` antes de correr Git en tu host ([lección 03, paso 4](../03-agent-at-work/README.es.md#lab-2--dejá-que-un-agente-mejore-el-helpdesk-assistant)).

### Lab 1 · Zed

**1.** Abrí Zed una vez antes de editar su configuración: un `settings.json` que escribimos antes del primer arranque de Zed había desaparecido después. Ahora decile a Zed cómo llegar al sandbox. Abrí la configuración de Zed (`zed: open settings`) y agregá esta conexión (también en [`code/zed-settings.json`](code/zed-settings.json)):

```jsonc
{
  "ssh_connections": [
    {
      "host": "helpdesk-ide.sbx",
      "nickname": "helpdesk sandbox",
      // Descarga el servidor de Zed en tu laptop y lo sube por SSH,
      // así el sandbox no necesita acceso a zed.dev
      "upload_binary_over_ssh": true,
      // Reenvía la API del sandbox a http://localhost:8000
      "port_forwards": [{ "local_port": 8000, "remote_port": 8000 }]
    }
  ]
}
```

**2.** Abrí el repositorio **dentro del sandbox**. El workspace se monta en la misma ruta absoluta que en tu host, así que desde la raíz del repositorio corré:

```bash
zed "ssh://helpdesk-ide.sbx$(pwd)"
```

O usá **Remote Projects** (`projects: open remote`), elegí *helpdesk sandbox* y la carpeta del repo.

**3.** Abrí la **terminal** de Zed: es una shell en el sandbox. Probá:

```bash
echo $HOME          # /home/agent
docker ps           # el daemon privado del sandbox
cd sample-app && docker compose up -d --build api
```

Gracias a `port_forwards`, <http://localhost:8000/docs> en tu host muestra la API corriendo en el sandbox. A diferencia de `sbx port publish` en la lección 03, esto funciona con el `127.0.0.1` por defecto de la API: el túnel termina en el localhost del propio sandbox. En nuestra corrida Zed subió su servidor (unos 110 MB) y el sandbox nunca contactó zed.dev. (Si el build falla con un error de certificado, mirá la [nota de troubleshooting de la lección 03](../03-agent-at-work/README.es.md#lab-2--dejá-que-un-agente-mejore-el-helpdesk-assistant).)

![Zed conectado al sandbox: la barra de título dice helpdesk sandbox, el editor muestra sample-app/app/main.py con un Python remoto, y la terminal muestra /home/agent, el usuario agent, el kernel del sandbox, un docker ps vacío y el prompt agent@helpdesk-ide](images/zed-remote.png)

*Zed 1.31 en Windows 11, `sbx` 0.55.0, 2 de diciembre de 2026. Mirá arriba a la izquierda: `helpdesk sandbox` es la conexión de tu configuración. El prompt de la terminal, `agent@helpdesk-ide`, es un shell en el sandbox. No pudimos tipear en Zed, así que la terminal arrancó con esos cinco comandos; los valores son reales.*

**4.** Abrí el **Agent Panel** y pasale la tarea de [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Vas a ver que los comandos de terminal y las ediciones del agente corren **en el sandbox**. (Este paso no lo corrimos. El servidor de Zed en el sandbox intentó llegar a `cdn.agentclientprotocol.com`, su registro de agentes, y Balanced lo bloqueó.)

> **Otro camino, del blog de Docker.** [How to use Claude Code in Zed with Docker Sandboxes](https://www.docker.com/blog/docker-sandboxes-claude-code-in-zed/) (7 de diciembre de 2026) no usa SSH. Claude Code corre en el sandbox, con el kit `claude-acp`, y Zed le habla por una entrada `agent_servers` en su configuración. El post se escribió en macOS con `sbx` 0.51.0. En Windows con `sbx` 0.57.0 corrimos solo el lado del sandbox: el kit se instala, y el agente responde al protocolo de Zed por `sbx exec -i`. No iniciamos sesión ni abrimos el panel de Zed.

> **Sabé qué está protegido.** El agente de Zed (y su conexión con el modelo) corre en tu host. El sandbox protege tu máquina de todo lo que el agente **ejecuta**: comandos de shell, instalaciones, builds y tests.

<details>
<summary>Troubleshooting de Zed</summary>

- **¿`Unsupported GPU` al arrancar Zed?** Pasa en máquinas virtuales y escritorios remotos, donde Windows dibuja por software. El propio mensaje de Zed da la salida: arrancalo con la variable de entorno `ZED_ALLOW_EMULATED_GPU=1`. A nosotros nos funcionó, y anduvo lento, como avisa el mensaje.
- **Probá primero SSH solo:** si `ssh helpdesk-ide.sbx` falla, Zed también va a fallar. Volvé a correr `sbx setup ssh`.
- **Errores de autenticación o de usuario:** Zed usa tu `ssh` y lee `~/.ssh/config`, donde `sbx` define el usuario para los hosts `*.sbx`. No pongas `username` en esta conexión en la configuración de Zed.
- **Logs:** corré `zed: open log` desde la paleta de comandos. Si encontrás un bug en la combinación Zed + Sandboxes, reportalo en [docker/sbx-releases](https://github.com/docker/sbx-releases/issues) y en [zed-industries/zed](https://github.com/zed-industries/zed/issues).
- **¿`failed to upload file via STFP/SCP … No such file or directory`?** `sbx` arranca las sesiones de SSH y SFTP en el workspace, no en tu home, y Zed sube su servidor a una ruta relativa (`.zed_server/…`). Nos pasó en uno de dos sandboxes. Copiá el servidor que Zed ya bajó en tu host, con rutas absolutas, y volvé a conectarte. Tomá el nombre del error, sin la parte `-download-…`, y usá tu versión de Zed. En Windows, en Git Bash:

```bash
N=zed-remote-server-stable-1.30.2+stable.398.610ea4b8de1c6e887f03563f067278002f41256e   # el nombre que muestra tu error
ssh helpdesk-ide.sbx "mkdir -p ~/.zed_server"
scp "$LOCALAPPDATA/Zed/remote_servers/stable/linux-x86_64/1.30.2.gz" "helpdesk-ide.sbx:/home/agent/.zed_server/$N.gz"
ssh helpdesk-ide.sbx "cd ~/.zed_server && gunzip -f $N.gz && chmod +x $N"
```
</details>

### Lab 2 · VS Code + Cline

**1.** Instalá la extensión **Remote - SSH** (`ms-vscode-remote.remote-ssh`) en VS Code.

**2.** Paleta de comandos → **Remote-SSH: Connect to Host…** → escribí `helpdesk-ide.sbx` a mano (los selectores no listan los hosts `*.sbx`). La primera conexión instala el servidor de VS Code en el sandbox.

**3.** **File → Open Folder…** y escribí la ruta absoluta del repo (la misma que en tu host). El selector remoto puede arrancar en `/home/agent`.

![VS Code conectado al sandbox: la barra de estado dice SSH: helpdesk-ide.sbx, el Explorador muestra el repositorio del curso, y la terminal muestra /home/agent, el usuario agent, el kernel del sandbox y un docker ps vacío](images/vscode-remote.png)

*VS Code 1.125 con Remote - SSH 0.124, `sbx` 0.55.0, 2 de diciembre de 2026. Mirá abajo a la izquierda: `SSH: helpdesk-ide.sbx`. La terminal es un shell en el sandbox: su home es `/home/agent`, su kernel no es el tuyo, y su Docker no tiene contenedores. La barra de título de la ventana está recortada.*

**4.** En la vista de extensiones buscá **Cline** y hacé clic en **Install in SSH: helpdesk-ide.sbx**. La extensión corre **dentro del sandbox**.

> En nuestra corrida esto falló. Balanced bloquea los hosts de donde viene la extensión (`<publisher>.gallery.vsassets.io` y `<publisher>.gallerycdn.vsassets.io`), y aun permitiéndolos, la descarga desde el sandbox cortó la conexión TLS. Lo que funcionó fue bajar la extensión en el host e instalar ese archivo en el sandbox. VS Code tiene una opción para eso, `"remote.downloadExtensionsLocally": true`, que no probamos.

**5.** Conseguí el **placeholder** de tu key. Se mostró en el Lab 0, o leelo desde una terminal del host:

```bash
sbx exec helpdesk-ide printenv OPENAI_API_KEY
```

Vas a ver algo como `sbx-cs-…`. **Esa no es tu key**, y esa es la idea.

**6.** En la configuración de Cline elegí el proveedor **OpenAI**, pegá el placeholder como API key y elegí un modelo. Los requests de Cline salen del sandbox con el placeholder; el proxy del host pone la key real solo para `api.openai.com`.

**7.** Pasale a Cline la tarea de [`code/AGENT_TASK.md`](code/AGENT_TASK.md). Como corre en el sandbox, podés dejar que apruebe comandos solo con mucha menos preocupación.

<details>
<summary>Troubleshooting de VS Code</summary>

- **¿Se traba instalando el servidor de VS Code o la extensión?** La descarga se hace desde adentro del sandbox. Corré `sbx policy log helpdesk-ide` en tu host para ver qué hosts se bloquearon y permitilos con `sbx policy allow network --sandbox helpdesk-ide <host>`. O configurá `"remote.SSH.localServerDownload": "always"` para que VS Code descargue el servidor en tu host y lo suba.
- **¿Loop de reconexión en macOS?** Configurá `"remote.SSH.useLocalServer": false` en tus settings de usuario de VS Code.
- **¿`Host key verification failed`?** Borrá todos los bloques `Docker Sandboxes (managed…)` de `~/.ssh/config`, desde su línea `>>>` hasta su línea `<<<`, y volvé a correr `sbx setup ssh`.
</details>

#### ¿Preferís la terminal? CLI de Cline dentro del sandbox

El sandbox `shell` no trae Node.js, y Balanced bloquea el espejo de paquetes de Debian. En tu host, permití el espejo solo para este sandbox y después abrí una shell:

```bash
sbx policy allow network --sandbox helpdesk-ide deb.debian.org
sbx exec -it helpdesk-ide bash
```

Después, dentro del sandbox:

```bash
sudo apt-get update && sudo apt-get install -y nodejs npm
sudo npm install -g cline
cline auth --provider openai-native --apikey "$OPENAI_API_KEY" --modelid gpt-6-luna   # guarda el placeholder, no tu key
cline --yolo "$(cat 05-your-editor/code/AGENT_TASK.md)"
```

Nosotros obtuvimos Node 20 y Cline 3.0.77. npm puede avisar que salteó los scripts de instalación de Cline, y Cline imprime `hostname: not found`; ninguna de las dos cosas lo frenó. (El build oficial de Node no arrancó: a la imagen le falta `libatomic`.)

El 16 de diciembre de 2026 (`sbx` 0.57.0) Cline terminó la tarea completa con `gpt-6-luna` en 57 segundos: cambió los dos archivos, construyó la imagen y corrió los tests con Docker dentro del sandbox, y dejó los cambios sin commitear en el workspace. Los 5 tests también pasaron en nuestro host. Dos cosas no fueron como está escrito. La key vino del kit `shell-credentials` (`OPENAI_API_KEY` era `proxy-managed`), no del custom secret de la sección 3. Y corrimos Cline por `sbx exec`, sin terminal: ahí, Cline 3.0.77 rechaza una carpeta en la que no confía, hasta que definís `CLINE_TRUST_WORKSPACE=1`.

`--yolo` aprueba automáticamente las herramientas del agente. La propia ayuda de Cline lo describe como *"DANGEROUS: use only in sandboxed environments"*. Justo donde estás.

> **¿Usás Azure OpenAI?** Apuntá Cline a tu recurso con `--baseurl https://<resource>.openai.azure.com/openai/v1` y dale un token con un custom secret, como en la [lección 07](../07-azure-foundry/README.es.md). La parte de la credencial nos funcionó: los dos pedidos llegaron a Azure con un token válido, y el token nunca entró al sandbox. Pero Cline no pudo usar nuestro deployment `gpt-6-luna`. Con `openai-native`, Azure pidió un header de generación de imágenes; con `openai`, rechazó herramientas junto con `reasoning_effort`. Probá con otro deployment.

### Lab 3 · Aider con el kit oficial

Aider no es un agente integrado, pero Docker publica un **kit** de la comunidad para él en [docker/sbx-kits-contrib](https://github.com/docker/sbx-kits-contrib/tree/main/aider): una imagen con Aider preinstalado y la inyección de credenciales ya configurada para OpenAI, Gemini y otros proveedores.

**1.** Guardá tu key de OpenAI como secret de servicio normal (el kit lo asocia a `api.openai.com`). Con guardar la key no alcanza: también aprobás, una vez y en una terminal, que los sandboxes la usen. Sin ninguna key guardada, el sandbox del kit avisó `no binding authorizes anthropic, gemini, openai`. En `sbx` 0.57.0, con una key guardada y ya aprobada para otro sandbox, el sandbox del kit recibió la key sin preguntar, y el aviso nombró solo `anthropic, gemini`. Si Aider recibe un 401, mirá la nota del binding en la [lección 03](../03-agent-at-work/README.es.md).

```bash
sbx secret set openai
```

**2.** Desde la **raíz del repositorio**, arrancá Aider en un sandbox nuevo. El kit usa por defecto un modelo de otro proveedor, así que elegí un modelo de OpenAI con el flag `--model` de Aider, después de `--`. Usamos `gpt-6-luna`, el más barato de la lista de precios de OpenAI en diciembre de 2026. Aider 0.86.2 no lo conoce, así que el segundo flag carga [dos líneas de configuración](code/aider.model.settings.yml) para él (la nota de abajo explica por qué):

```bash
sbx run --name helpdesk-aider docker.io/sbx/aider-kit:latest -- --model openai/gpt-6-luna --model-settings-file 05-your-editor/code/aider.model.settings.yml
```

En una terminal, `sbx` primero nos pidió aprobar las credenciales del kit para los proveedores que no teníamos guardados, `anthropic` y `gemini`. La respuesta por defecto, `3`, es arrancar sin ellas.

> El kit es un *sandbox kit* (un agente completo), así que su referencia va donde iría el nombre del agente. `--kit` es solo para *mixins* que agregan herramientas a un agente integrado. (El README del kit todavía muestra una forma vieja, `--kit … aider`.)

**3.** Dentro de Aider, agregá los archivos que tiene que editar y pegá la tarea:

```text
/add sample-app/app/main.py sample-app/tests/test_main.py
```

Después pegá el contenido de [`code/AGENT_TASK.md`](code/AGENT_TASK.md).

**4.** Aider hace **auto-commit** de cada cambio. Como el workspace es la raíz del repo, esos commits quedan en tu repositorio. Revisalos en tu host:

```bash
git log --oneline -5
git show HEAD
```

Esos commits llevan **tu** nombre y email: `sbx` copia tu identidad global de Git al sandbox. (En un host sin identidad global, nuestro commit quedó firmado como `Your Name`.) Y Aider cambia el workspace aun antes de llamar al modelo: en nuestra corrida agregó `.aider*` al `.gitignore` y escribió archivos `.aider.*`, entre ellos el historial del chat.

> **¿Usás Azure OpenAI con el kit?** El `OPENAI_API_KEY` propio del kit (un marcador `proxy-managed`) tapa a un custom secret con el mismo nombre, así que usá `AIDER_OPENAI_API_KEY` y `AIDER_OPENAI_API_BASE`. Nuestro pedido llegó a Azure con un token válido, pero `gpt-6-luna` rechazó el `temperature` 0 que Aider manda a los modelos que no conoce. La nota de abajo tiene un arreglo que funcionó con OpenAI; con Azure no lo probamos.

> **¿Por qué el archivo de configuración?** Aider 0.86.2 manda `temperature` 0 a los modelos que no conoce, y `gpt-6-luna` lo rechaza: `'temperature' does not support 0 with this model. Only the default (1) value is supported.` El archivo dice `use_temperature: false` para ese modelo, con el mismo nombre que le pasás a `--model`. El arreglo sale del post de Docker de abajo. Para otro modelo, cambiá el nombre en los dos lugares.
>
> Lo corrimos en `sbx` 0.57.0 (16 de diciembre de 2026). Sin el archivo: el error, y ningún cambio. Con el archivo y la tarea completa: Aider cambió los dos archivos y los commiteó en 25 segundos por US$ 0,0015. No hizo el punto 4: Aider respondió que no podía correr comandos, y el sandbox del kit no tiene motor de Docker. Ese comando lo corrimos en nuestro host, y los 5 tests pasaron. Fue una sola corrida, no interactiva (`--message-file`, por `sbx exec`).

> **Otro camino, del blog de Docker.** [How to Use Docker Sandboxes with Aider](https://www.docker.com/blog/docker-sandboxes-aider/) (8 de diciembre de 2026) no usa este kit. Instala Aider en un sandbox `shell` con el kit `shell-credentials`, en clone mode, con un modelo de Anthropic. De ahí sale el arreglo de `temperature` de la nota de arriba. El post se escribió en macOS con `sbx` 0.51.0. En Windows con `sbx` 0.57.0 lo corrimos dos veces con modelos de OpenAI, `gpt-4.1-mini` y después `gpt-6-luna` con el arreglo: lo creamos desde una terminal para aprobar solo la credencial de `openai`, Aider agregó un endpoint y un test y los commiteó en el sandbox, y nada llegó a nuestro repositorio hasta el `git fetch`. Creado sin terminal antes de esa aprobación, el sandbox no recibió la credencial, como avisa el post. Después, un sandbox nuevo recibió la key sin preguntar.

> ¿Querés que los commits queden aislados hasta revisarlos? Usá clone mode: agregá `--clone` al `sbx run` y traelos con `git fetch sandbox-helpdesk-aider` (ver [lección 04 · Lab 1](../04-review-its-work/README.es.md#lab-1--dos-agentes-un-repo-clone-mode)).

### Limpieza

```bash
sbx stop helpdesk-ide helpdesk-aider   # sbx rm rechaza un sandbox que sigue corriendo
sbx rm helpdesk-ide helpdesk-aider
sbx secret rm        # lista tus secretos: elegí el custom por número (si ya no lo necesitás)
```

Para sacar la configuración de SSH: `sbx setup ssh remove`.

---

## ¿Qué configuración elijo?

| Si... | Usá |
|---|---|
| Amás Zed y querés su agente, pero con ejecución segura | **Zed remoto** (Lab 1) |
| Vivís en VS Code y usás Cline | **Remote-SSH + Cline** (Lab 2) |
| Querés corridas totalmente autónomas, con las llamadas al modelo también en el sandbox | **CLI de Cline** o **kit de Aider** (Labs 2–3) |
| Querés una configuración reproducible para todo el equipo | Cualquiera de las anteriores + un [`sbxenv.yaml`](../sbxenv.yaml) (lección 04 · Lab 2) |

## Desafío

**La misma tarea, dos herramientas.** Corré [`code/AGENT_TASK.md`](code/AGENT_TASK.md) con dos configuraciones distintas de esta lección, cada una en **su propio** sandbox. Compará:

1. Tiempo hasta tener los tests en verde
2. Calidad del diff (¿lo mergearías?)
3. Actividad de red: `sbx policy log <sandbox>`. ¿Cuál accedió a más hosts? ¿Alguna sorpresa?

Bonus: creá un tercer sandbox con `--deny-network` para un host que viste en el log y mirá cómo reacciona cada herramienta.

## Quiz

<details>
<summary>1. ¿Qué tenés que configurar para entrar por SSH a un sandbox, y qué puerto usa?</summary>

Solo correr `sbx setup ssh` una vez. No hay puerto ni clave SSH: el daemon de `sbx` hace de relay por un socket local y requiere un login activo de Docker.
</details>

<details>
<summary>2. Con el desarrollo remoto de Zed, ¿desde dónde habla el Agent Panel con el modelo?</summary>

Desde tu **host**: el cliente de Zed hace las llamadas al LLM. El sandbox corre los archivos, las terminales, los language servers y todos los comandos que ejecuta el agente.
</details>

<details>
<summary>3. ¿Por qué pegar el placeholder <code>sbx-cs-…</code> en Cline en vez de tu key real?</summary>

Porque Cline corre dentro del sandbox. Con el placeholder, la key real nunca entra al sandbox: el proxy del host la reemplaza solo en los requests a `api.openai.com`.
</details>

<details>
<summary>4. Aider hizo tres auto-commits que no te gustan. ¿Cuál es la forma más segura de evitarlo la próxima vez?</summary>

Arrancar el sandbox de Aider en **clone mode** (`--clone`): los commits quedan en el clon privado del sandbox hasta que hacés `git fetch sandbox-<nombre>` y decidís.
</details>

## Recursos

- [Integraciones con editores y apps (SSH)](https://docs.docker.com/ai/sandboxes/integrations/) y [VS Code](https://docs.docker.com/ai/sandboxes/integrations/vscode/)
- [Custom secrets](https://docs.docker.com/ai/sandboxes/configuration/credentials/#custom-secrets)
- [Desarrollo remoto en Zed](https://zed.dev/docs/remote-development)
- [How to use Claude Code in Zed with Docker Sandboxes](https://www.docker.com/blog/docker-sandboxes-claude-code-in-zed/) (blog de Docker, 7 de diciembre de 2026)
- [CLI de Cline](https://github.com/cline/cline/tree/main/apps/cli)
- [Kit de Aider](https://github.com/docker/sbx-kits-contrib/tree/main/aider) · [Docs de Aider](https://aider.chat/docs/)
- [How to Use Docker Sandboxes with Aider](https://www.docker.com/blog/docker-sandboxes-aider/) (blog de Docker, 8 de diciembre de 2026)
- [Kits de la comunidad (sbx-kits-contrib)](https://github.com/docker/sbx-kits-contrib)

## Próxima lección

[06 · Cloud Sandboxes](../06-cloud/README.es.md): empezá en tu laptop, terminá en la nube.
