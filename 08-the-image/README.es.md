# 08 · La imagen

[English](README.md) | **Español**

<p align="center">
  <img src="images/cover.es.svg" alt="Portada de la lección 08: La imagen. Medir tres imágenes de la misma app, y leer un escaneo de vulnerabilidades como una lista y no como un puntaje." width="100%">
</p>

> ~40 minutos · Docker Desktop, o Docker Engine con la CLI de Scout · Una cuenta gratis de Docker, con sesión iniciada (`docker login`) · Sin `sbx`, sin API key
>
> Corrida de verdad en Windows 11 con Docker Desktop 4.78 (Engine 29.5.3, CLI de Scout 1.21.0) el 2 de diciembre de 2026. Las salidas de abajo son de esa corrida, recortadas donde ves `...`. **Los resultados de un escaneo cambian todos los días**: tus números van a ser otros, y la forma de leerlos no. Corrimos los labs de nuevo el 17 de diciembre de 2026 (Engine 29.10.2, CLI de Scout 1.28.0): las mismas respuestas, y otros números, que están en el Lab 4. Todavía no se corrió en macOS ni en Linux: mirá [qué está probado](../docs/lab-validation.md).

> **¿Tenés solo 5 minutos?** Hacé los pasos 1 y 2 del [Lab 2](#lab-2--etapas-y-un-usuario): construí la imagen que trae el curso y preguntale con qué usuario corre y qué lleva. Después compará con la respuesta del primer borrador en el [Lab 1](#lab-1--medí-el-primer-borrador), paso 3: `root`. Esta parte solo necesita Docker.

## Introducción

En la [lección 03](../03-agent-at-work/README.es.md) un agente construyó la imagen de HelpDesk dentro de su sandbox. El sandbox desaparece cuando lo borrás. **La imagen queda**: es lo que subís, y lo que otra gente corre.

Un agente al que le pedís un Dockerfile escribe uno que funciona. Una persona apurada también. Esta lección mide tres imágenes de la misma app: un primer borrador, la que trae este curso, y una sobre una base endurecida. Uno de los resultados nos sorprendió, y lo dejamos.

## Contrato de confianza

| Pregunta | Respuesta | Comprobalo |
|---|---|---|
| ¿En qué confío? | En quien publica la imagen base, en cada paquete que va encima, y en la base de datos que lee tu escáner | Lab 4 |
| ¿Qué ve el agente? | Todo lo que hay dentro de la imagen donde corre. En el primer borrador: los tests, el archivo de Compose, un shell y un gestor de paquetes | Labs 1 a 3 |
| ¿A dónde se conecta? | A cualquier lado. Ninguna imagen limita la red: lo hace quien la corre | Lab 5, paso 2 |
| **¿Qué no protege esto?** | Las vulnerabilidades que todavía no tienen arreglo, los bugs de tu propio código, y lo que el escáner no conoce. La imagen endurecida igual tuvo hallazgos | Lab 4 |

Acá "el agente" es cualquier código que llega a correr en el contenedor: tu app, un agente, o alguien que entró por cualquiera de los dos.

## Objetivos

- Medir una imagen: su tamaño, su usuario y lo que tiene adentro
- Dejar afuera los tests y las herramientas de build con etapas, y correr con un usuario que no es root
- Construir sobre una imagen base endurecida, y decir qué saca y qué no
- Leer un escaneo como una lista para recorrer, no como un puntaje
- Arrancar un contenedor con menos de lo que viene por defecto

---

## Conceptos

### 1. Una imagen es todo lo que copiaste

`COPY . .` copia la carpeta: los tests, el archivo de Compose, el propio Dockerfile. `pip install -r requirements-dev.txt` suma las herramientas de test. Nada de eso hace falta para responder un request, y todo queda ahí para quien entre.

Las **etapas** lo resuelven. Cada `FROM` empieza una etapa nueva, y solo la última se convierte en la imagen. El [Dockerfile de la app de ejemplo](../sample-app/Dockerfile) tiene tres:

```mermaid
flowchart LR
    B["base<br/>Python y las librerías de la app"] --> T["test<br/>suma pytest y los tests<br/>nunca se publica"]
    B --> R["runtime<br/>suma la app y un usuario no root<br/>esta es la imagen"]
```

### 2. Root es lo que viene por defecto

Si el Dockerfile no tiene una línea `USER`, la app corre como `root` dentro del contenedor. La [lección 01](../01-agents-act/README.es.md) mostró lo que un contenedor comparte con tu máquina. Un proceso root es el peor que podés tener ahí cuando otra cosa falla.

### 3. La mayor parte de tu imagen no es tuya

La app son unos pocos archivos. Todo lo demás viene de la línea que dice `FROM`:

| Base | Qué es | Paquetes en nuestra imagen |
|---|---|---|
| `python:3.15` | Un Debian completo, con compiladores y herramientas | 665 |
| `python:3.15-slim` | Lo mismo, con mucho menos instalado | 167 |
| `dhi.io/python:3.15` | Una [Docker Hardened Image](https://docs.docker.com/dhi/): sin shell, sin `apt`, no root por defecto | 112 |

Un tag como `3.15-slim` es un nombre que se mueve: mañana puede apuntar a otra imagen. Un **digest** (`@sha256:...`) nombra una imagen exacta. El Lab 5 lo lee.

### 4. Un escaneo es una lista, no un puntaje

Un escáner lee la lista de paquetes de la imagen y busca cada uno en una base de datos de vulnerabilidades conocidas. De ahí salen tres cosas para recordar:

- Solo conoce lo que hoy está en su base de datos.
- Dos publicadores pueden calificar distinto la misma falla, así que **las cuentas de bases distintas no se comparan**.
- Un hallazgo con arreglo es trabajo para vos. Un hallazgo sin arreglo es un riesgo que hay que conocer. No son el mismo renglón de tu plan.

---

## Práctica

> Corré todo desde la **raíz del repositorio**. Antes iniciá sesión con `docker login`: Scout lo pide, y no probamos `dhi.io` sin sesión.

### Lab 1 · Medí el primer borrador

**1.** Leé [`code/Dockerfile.first-draft`](code/Dockerfile.first-draft). Es corto, y funciona:

```dockerfile
FROM python:3.15
WORKDIR /app
COPY . .
RUN pip install -r requirements-dev.txt
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**2.** Construilo:

```bash
docker build -f 08-the-image/code/Dockerfile.first-draft -t helpdesk:first-draft sample-app
```

**3.** Preguntale con qué usuario corre:

```bash
docker run --rm helpdesk:first-draft id
```

```text
uid=0(root) gid=0(root) groups=0(root)
```

**4.** Mirá lo que lleva adentro:

```bash
docker run --rm helpdesk:first-draft ls
docker run --rm helpdesk:first-draft pytest --version
```

```text
Dockerfile
README.md
app
compose.yaml
data
pytest.ini
requirements-dev.txt
requirements.txt
tests
pytest 9.2.0
```

La app necesita `app` y `data`. El resto vino con `COPY . .`.

### Lab 2 · Etapas y un usuario

**1.** Construí la imagen que trae este curso. Su [Dockerfile](../sample-app/Dockerfile) es el del concepto 1:

```bash
docker build -t helpdesk:slim sample-app
```

**2.** Hacele las mismas preguntas:

```bash
docker run --rm helpdesk:slim id
docker run --rm helpdesk:slim ls
docker run --rm helpdesk:slim pytest --version
```

```text
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
app
data
requirements.txt
docker: Error response from daemon: ... exec: "pytest": executable file not found in $PATH
```

Un usuario común, sin tests, sin `pytest`. El error es la buena noticia.

**3.** Igual tiene una caja de herramientas:

```bash
docker run --rm helpdesk:slim sh -c 'for t in sh pip apt-get; do command -v $t; done'
```

```text
/usr/bin/sh
/usr/local/bin/pip
/usr/bin/apt-get
```

Un shell, un instalador de paquetes de Python y un instalador de paquetes del sistema. La app no usa ninguno.

### Lab 3 · Una base endurecida

Acá es donde termina el lab:

<p align="center">
  <img src="images/card-image.es.svg" alt="Sesión de terminal de la lección 08: la misma app en tres imágenes, de 1,76 GB a 166 MB, y la imagen endurecida igual responde a pip --version." width="100%">
</p>

**1.** Leé [`code/Dockerfile.hardened`](code/Dockerfile.hardened). La etapa de build usa la imagen `-dev`, que tiene shell y puede instalar paquetes. La etapa de runtime recibe solo el resultado:

```dockerfile
FROM dhi.io/python:3.15-dev AS build
WORKDIR /app
RUN python -m venv --without-pip /opt/venv
COPY requirements.txt .
RUN pip --python /opt/venv/bin/python install --no-cache-dir -r requirements.txt

FROM dhi.io/python:3.15 AS runtime
...
COPY --from=build /opt/venv /opt/venv
COPY app ./app
COPY data ./data
```

**2.** Construilo:

```bash
docker build -f 08-the-image/code/Dockerfile.hardened -t helpdesk:hardened sample-app
```

**3.** No hay un comando `id` para preguntar, así que preguntale a Python. Después pedile un shell:

```bash
docker run --rm helpdesk:hardened python -c "import os; print('uid', os.getuid())"
docker run --rm --entrypoint sh helpdesk:hardened
```

```text
uid 65532
docker: Error response from daemon: ... exec: "sh": executable file not found in $PATH
```

No es root, y el Dockerfile no tiene una línea `USER`: lo decidió la imagen base. Shell no hay.

**4.** Esperábamos que tampoco hubiera `pip`. Hay uno:

```bash
docker run --rm helpdesk:hardened pip --version
```

```text
pip 26.3 from /usr/lib/python3/dist-packages/pip (python 3.15)
```

"Endurecida" es una palabra. Lo que la imagen contiene es algo que se comprueba.

**5.** Compará las tres:

```bash
docker image ls helpdesk
```

```text
IMAGE                  ID             DISK USAGE   CONTENT SIZE   EXTRA
helpdesk:first-draft   678922895fe4       1.76GB          456MB
helpdesk:hardened      2b8f2a1c9e4e        166MB         36.5MB
helpdesk:slim          29f484c84aa2        241MB         57.3MB
```

La misma app, de 1,76 GB a 166 MB.

### Lab 4 · Escaneá, y después leé

**1.** Escaneá las tres imágenes:

```bash
docker scout quickview helpdesk:first-draft
docker scout quickview helpdesk:slim
docker scout quickview helpdesk:hardened
```

Cada una imprime una línea como esta. `C`, `H`, `M` y `L` son críticas, altas, medias y bajas:

```text
 Target             │  helpdesk:first-draft  │    0C    12H    35M   230L    17?
```

Las nuestras, lado a lado:

| Imagen | Paquetes | Críticas | Altas | Medias | Bajas |
|---|---|---|---|---|---|
| `helpdesk:first-draft` | 665 | 0 | 12 | 35 | 230 |
| `helpdesk:slim` | 167 | 0 | 6 | 4 | 29 |
| `helpdesk:hardened` | 112 | **1** | **16** | 57 | 20 |

El primer escalón es el que esperarías. El segundo no: **la imagen endurecida tiene más hallazgos críticos y altos que la slim**. Lo corrimos de nuevo con la CLI de Scout 1.30.0 y dio los mismos números para la slim y la endurecida. Así que hay que leer la lista.

**2.** Mirá qué paquetes los traen:

```bash
docker scout cves --only-severity critical,high --format only-packages --only-vuln-packages helpdesk:slim
docker scout cves --only-severity critical,high --format only-packages --only-vuln-packages helpdesk:hardened
```

```text
    Name    │ Version │ Type │       Vulnerabilities
 msgpack    │ 1.1.2   │ pypi │    0C     3H     0M     0L
 setuptools │ 70.3.0  │ pypi │    0C     1H     0M     0L
 urllib3    │ 2.7.0   │ pypi │    0C     2H     0M     0L
```

```text
        Name        │           Version           │ Type │       Vulnerabilities
 expat              │ 2.9.0-1~deb13u1+dhi3        │ deb  │    0C     2H     0M     0L
 ncurses            │ 6.5+20250216-2+deb13u0+dhi5 │ deb  │    0C     2H     0M     0L
 openssl            │ 3.5.9-1~deb13u1+dhi2        │ deb  │    0C     2H     0M     0L
 python3-pip        │ 26.3-0                      │ deb  │    0C     2H     0M     0L
 python3-setuptools │ 84.2.1-1                    │ deb  │    0C     3H     0M     0L
 python3-wheel      │ 0.48.0-1                    │ deb  │    1C     3H     0M     0L
 setuptools         │ 70.3.0                      │ pypi │    0C     1H     0M     0L
 sqlite3            │ 3.46.1-7+deb13u2+dhi4       │ deb  │    0C     1H     0M     0L
```

Lo que encontramos al seguir cada lista:

- **Slim:** ninguno de los tres es una dependencia de la app. Son las copias que `pip` lleva dentro de sí mismo: el `vendor.txt` del propio `pip` en esa imagen lista exactamente `msgpack==1.1.2`, `urllib3==2.7.0` y `setuptools==70.3.0`. Los seis hallazgos están en una herramienta que la app, cuando corre, nunca usa.
- **Endurecida:** el crítico y nueve de los dieciséis altos están en `pip`, `setuptools` y `wheel`: herramientas de empaquetado, como el `pip` que encontró el paso 4 del Lab 3. El resto está en librerías del sistema.
- **La misma librería, dos calificaciones.** Las dos imágenes parten de SQLite `3.46.1-7+deb13u2` (la endurecida le agrega su propio sufijo). Para el mismo CVE el reporte dice *baja* en el paquete de Debian y *alta* en el endurecido. Las dos parten de OpenSSL `3.5.9-1~deb13u1`, y los dos hallazgos altos de OpenSSL no aparecen en el reporte de la slim. Los paquetes vienen de dos publicadores, cada uno con su propia lista de avisos.

Ese último punto es el concepto 4. Las dos columnas de números no miden lo mismo, así que "16 contra 6" no te dice cuál imagen es más segura.

> **Dos semanas después.** Construimos y escaneamos de nuevo las tres imágenes el 17 de diciembre de 2026:
>
> | Imagen | Paquetes | Críticas | Altas | Medias | Bajas |
> |---|---|---|---|---|---|
> | `helpdesk:first-draft` | 663 | 2 | 24 | 76 | 252 |
> | `helpdesk:slim` | 167 | 2 | 3 | 6 | 29 |
> | `helpdesk:hardened` | 113 | 0 | 12 | 26 | 14 |
>
> El cuadro se movió. Las dos críticas ahora están en la imagen slim, las dos en `perl` y sin arreglo, y la hardened no tiene ninguna. La hardened sigue teniendo más altas que la slim, 12 contra 3. La respuesta del paso 3 no cambió: un solo hallazgo con arreglo, `setuptools` 70.3.0. Nadie tocó estos Dockerfiles en el medio. Cambiaron las listas de vulnerabilidades conocidas, y también las imágenes base detrás de los tags.

**3.** Hacé la pregunta que te da trabajo para hacer: ¿cuáles de estos tienen arreglo?

```bash
docker scout cves --only-severity critical,high --only-fixed helpdesk:hardened
```

```text
   0C     1H     0M     0L  setuptools 70.3.0
pkg:pypi/setuptools@70.3.0

    x HIGH CVE-2025-47273 [Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')]
      ...
      Affected range : <78.1.1
      Fixed version  : 78.1.1
      ...

1 vulnerability found in 1 package
```

Uno. Los otros hallazgos, el crítico incluido, dicen `Fixed version : not fixed`: hoy no hay una versión a la cual actualizar.

Docker publica además su propia declaración sobre cada hallazgo de la base endurecida, en un formato llamado [VEX](https://docs.docker.com/dhi/core-concepts/vex/). Las leímos con `docker scout vex get registry://dhi.io/python:3.15 --output vex.json`. De los diez CVE críticos y altos distintos de nuestra imagen, tres decían *affected*, tres *under investigation*, dos tenían respuestas distintas según el paquete, y dos no tenían declaración. O sea que el publicador tampoco dice cero. Te dice dónde está parado con cada uno, que es más que una cuenta.

### Lab 5 · Correla con menos

La imagen decide qué hay adentro. **Vos** decidís cómo corre.

**1.** Arrancá la imagen endurecida con el sistema de archivos en solo lectura, sin capacidades de Linux y sin forma de ganar privilegios:

```bash
docker run -d --rm --name helpdesk-locked --read-only --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:8000:8000 helpdesk:hardened
curl -s http://127.0.0.1:8000/
docker exec helpdesk-locked python -c "open('/app/x', 'w')"
docker stop helpdesk-locked
```

```text
5b86a18534a285e2645b6fc9307f5dfbdc9aee4c745860cc9264c50e882dd1ca
{"name":"HelpDesk Assistant","docs":"/docs"}
Traceback (most recent call last):
  ...
OSError: [Errno 30] Read-only file system: '/app/x'
helpdesk-locked
```

La app responde, y no puede escribir en su propia carpeta. En Windows PowerShell escribí `curl.exe` en lugar de `curl`.

**2.** Con la red pasa lo mismo. La imagen no la limita; la limita cómo la corrés:

```bash
docker run --rm helpdesk:hardened python -c "import urllib.request as u; print(u.urlopen('https://example.com').status)"
docker run --rm --network none helpdesk:hardened python -c "import urllib.request as u; print(u.urlopen('https://example.com').status)"
```

```text
200
Traceback (most recent call last):
  ...
urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>
```

Una imagen endurecida llegó a internet sin pedir permiso. Por eso las lecciones 02 a 07 ponen una política **afuera** de lo que corre.

**3.** Leé el digest que hay detrás de un tag:

```bash
docker buildx imagetools inspect dhi.io/python:3.15 --format '{{.Manifest.Digest}}'
```

```text
sha256:e8b42dfa624fca10140536ae2244c711c772f8fd03ee2f860bfb482299a05f1d
```

El tuyo puede ser otro: un tag se mueve. Escrita como `FROM dhi.io/python:3.15@sha256:...`, la base deja de moverse. Eso es más seguro y también es un trabajo: una base fijada no recibe arreglos hasta que alguien cambia esa línea, así que fijala solo si algo (Dependabot, por ejemplo) propone las actualizaciones.

### Limpieza

```bash
docker image rm helpdesk:first-draft helpdesk:slim helpdesk:hardened
```

---

## Desafío

1. **Arreglá el primer borrador sin cambiarle la base.** Agregá un `USER`, y copiá solo lo que la app necesita. Medilo de nuevo con el Lab 1. ¿Qué sigue ahí?
2. **Leé las declaraciones del publicador.** Bajá el archivo VEX con el comando del Lab 4 y buscá qué dice sobre el hallazgo crítico de tu escaneo.
3. **Sacá el que tiene arreglo.** Un hallazgo alto tiene arreglo. Encontrá dónde vive esa copia de `setuptools` en la imagen. Nosotros no la encontramos.
4. **Pedíselo a un agente.** En un sandbox de la [lección 03](../03-agent-at-work/README.es.md), pedile a tu agente un Dockerfile para la app de ejemplo, sin mostrarle el nuestro. Medí lo que escribió con los Labs 1 y 4.

## Quiz

<details>
<summary>1. La imagen slim tiene 6 hallazgos altos y la endurecida tiene 16. ¿Cuál es más segura?</summary>

Los números no responden eso. Los paquetes vienen de dos publicadores que califican distinto las mismas fallas. Compará qué contiene cada imagen, qué hallazgos tienen arreglo, y qué dice el publicador sobre los demás.
</details>

<details>
<summary>2. ¿Por qué la etapa de runtime no tiene <code>pytest</code>, si el Dockerfile lo instala?</summary>

Se instala en la etapa <code>test</code>. Solo la última etapa se convierte en la imagen, y la etapa de runtime parte de <code>base</code>, no de <code>test</code>.
</details>

<details>
<summary>3. La imagen endurecida no tiene shell. ¿El código que corre adentro igual puede llegar a internet?</summary>

Sí. Recibimos un <code>200</code> de <code>example.com</code>. La imagen decide qué hay adentro; la red la decide quien la corre, con <code>--network</code> o con la política de un sandbox.
</details>

<details>
<summary>4. ¿Qué ganás y qué tomás a tu cargo cuando fijás una imagen base por digest?</summary>

Ganás una base que no puede cambiar sin que te enteres. Tomás a tu cargo las actualizaciones: ningún arreglo llega hasta que alguien cambia el digest.
</details>

## Recursos

- [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/) y [buenas prácticas para Dockerfiles](https://docs.docker.com/build/building/best-practices/)
- [Docker Hardened Images](https://docs.docker.com/dhi/) y [cómo usan VEX](https://docs.docker.com/dhi/core-concepts/vex/)
- [Docker Scout](https://docs.docker.com/scout/)
- [Seguridad de Docker Engine](https://docs.docker.com/engine/security/): capacidades, contenedores de solo lectura y el resto de las opciones de ejecución

## Próxima lección

[09 · Modelos locales](../09-local-models/README.es.md)
