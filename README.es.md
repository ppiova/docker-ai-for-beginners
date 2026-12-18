<p align="center">
  <img src="images/banner.svg" alt="Docker AI for Beginners" width="100%">
</p>

# Docker AI for Beginners

**Dale autonomía a un agente de código. Después comprobá qué puede y qué no puede hacer.**

[![CI](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml/badge.svg)](https://github.com/ppiova/docker-ai-for-beginners/actions/workflows/ci.yml) [![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE) [![sbx 0.55 o posterior](https://img.shields.io/badge/sbx-0.55%2B-1f6feb.svg)](00-setup/README.es.md) [![Qué está probado](https://img.shields.io/badge/labs-mir%C3%A1%20qu%C3%A9%20se%20corri%C3%B3-2da44e.svg)](docs/lab-validation.md)

[English](README.md) | **Español**

Los agentes de código eligen qué ejecutar, qué leer y qué cambiar. Aprobar cada comando les quita sentido; no aprobar ninguno es un riesgo. Este curso enseña la tercera opción: poner al agente dentro de un límite y verificar ese límite vos mismo.

El límite es [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) (`sbx`): cada agente corre en su propia microVM, con su propio Docker y solo la red que vos permitís.

## Cómo funciona

El agente comparte una carpeta con vos, y todo lo que manda pasa por un proxy en tu máquina que aplica tus reglas:

<p align="center">
  <img src="images/how-it-works.es.svg" alt="Cómo funciona un sandbox. En tu máquina: la carpeta de tu proyecto, la única que comparte; un proxy con tu política de red que revisa cada pedido y agrega tu clave solo en los pedidos al proveedor del agente; y tus claves reales, que nunca entran al sandbox. En el sandbox, su propia microVM: el agente de código, que usa sudo, paquetes y Docker, y su propio Docker. A internet llega solo lo que la política permite. Lo que esto no protege: la carpeta compartida, tus datos en sitios permitidos, y lo que puede hacer una clave permitida." width="100%">
</p>

## Miralo en cinco minutos

Con [`sbx` instalado y con sesión iniciada](00-setup/README.es.md), este script crea un sandbox sin IA adentro, te muestra su límite y sus reglas de red, y lo borra al final. No necesita API key ni cuenta de ningún agente:

```bash
git clone https://github.com/ppiova/docker-ai-for-beginners.git
cd docker-ai-for-beginners
./02-first-sandbox/code/policy-lab.sh
```

Si nunca usaste `sbx`, elegí antes un preset de red con `sbx policy init balanced`. La [lección 02](02-first-sandbox/README.es.md) hace lo mismo, paso a paso. Esto es parte de lo que vas a ver:

<p align="center">
  <img src="images/card-policy.es.svg" alt="Sesión de terminal de la lección 02: un pedido del sandbox a example.com queda bloqueado, una regla lo permite solo para ese sandbox, y el mismo pedido devuelve 200." width="100%">
</p>

<details>
<summary>En Windows</summary>

Corré el script desde Git Bash, o usá `02-first-sandbox\code\policy-lab.ps1` en PowerShell. Si PowerShell dice que la ejecución de scripts está deshabilitada, corré:

```powershell
powershell -ExecutionPolicy Bypass -File .\02-first-sandbox\code\policy-lab.ps1
```

</details>

Cada lección también empieza con un camino de cinco minutos, para cuando tenés poco tiempo.

## El contrato de confianza

Cada lección responde las mismas cuatro preguntas y te da un comando para comprobar cada respuesta:

1. ¿En qué confío?
2. ¿Qué ve el agente?
3. ¿A dónde se conecta?
4. **¿Qué *no* protege esto?**

## Lecciones

<p align="center">
  <img src="images/course-map.es.svg" alt="El mapa del curso: doce lecciones en orden, con el color de su pilar y lo que necesita cada una: 00 Preparación, 01 Los agentes actúan, 02 Tu primer sandbox, 03 Un agente trabajando, 04 Revisar lo que hizo, 05 Sandboxes con tu editor, 06 Cloud Sandboxes, 07 Tu modelo en Azure, 08 La imagen, 09 Modelos locales, 10 Herramientas con MCP, 11 Tu contrato de confianza." width="100%">
</p>

Seguilas en orden; la 06 y la 07 son opcionales. El curso completo lleva unas 7 horas, o unas 6 sin las opcionales. Todas comparten un ejemplo, el [HelpDesk Assistant](sample-app/), una API chica en Python que los agentes mejoran desde adentro de sandboxes.

| # | Lección | Vas a | Pilar | Tiempo | Necesita |
|---|---|---|---|---|---|
| 00 | [Preparación](00-setup/README.es.md) | Instalar las herramientas y correr la app de ejemplo | Bases | 15 min | Docker |
| 01 | [Los agentes actúan](01-agents-act/README.es.md) | Ver, en cinco experimentos, por qué un contenedor no alcanza | Bases | 20 min | Docker |
| 02 | [Tu primer sandbox](02-first-sandbox/README.es.md) | Mirar adentro de una microVM y controlar su red | Runtime | 25 min | `sbx`, Docker |
| 03 | [Un agente trabajando](03-agent-at-work/README.es.md) | Dejar que un agente trabaje con claves que no puede leer, y revisar antes de confiar | Runtime | 30 min | `sbx`, cuenta del agente |
| 04 | [Revisar lo que hizo](04-review-its-work/README.es.md) | Dejar a los agentes fuera de tu repositorio con clone mode | Runtime | 25 min | `sbx`, cuenta del agente |
| 05 | [Sandboxes con tu editor](05-your-editor/README.es.md) *(experimental)* | Usar Zed, VS Code + Cline o Aider con un sandbox | Runtime | 40 min | `sbx`, un editor, una API key |
| 06 | [Cloud Sandboxes](06-cloud/README.es.md) *(opcional)* | Empezar en tu laptop y terminar en la nube | Runtime | 45 min | Un servicio **pago**: piden tarjeta |
| 07 | [Tu modelo en Azure, sin claves](07-azure-foundry/README.es.md) *(opcional)* | Correr el agente con un modelo en Microsoft Foundry, con Entra ID y sin API key | Ecosistema | 45 min | Una suscripción **paga** de Azure |
| 08 | [La imagen](08-the-image/README.es.md) | Medir tres imágenes de la misma app, y leer un escaneo de vulnerabilidades como una lista y no como un puntaje | Supply chain | 40 min | Docker, una cuenta gratis de Docker |
| 09 | [Modelos locales](09-local-models/README.es.md) *(experimental)* | Correr el agente con un modelo en tu máquina, y probar a dónde fue el prompt | Ecosistema | 60 min | `sbx`, 1 GB de disco y 13 GB más para el Lab 5, sin API key |
| 10 | [Herramientas con MCP](10-tools-mcp/README.es.md) | Darle una herramienta a un agente sin darle el token, y elegir qué herramientas recibe un sandbox | Ecosistema | 45 min | `sbx`, Docker, sin API key |
| 11 | [Capstone: tu contrato de confianza](11-capstone/README.es.md) | Escribir lo que creés sobre un agente como afirmaciones con comprobaciones, probarlas y romperlas a propósito | Los tres | 40 min | `sbx`, Docker, sin API key |

**Extra, después del capstone.** Las lecciones de arriba tratan del agente; esta trata de tu app.

| # | Lección | Vas a | Pilar | Tiempo | Necesita |
|---|---|---|---|---|---|
| 12 | [Tu app con un modelo local](12-app-local-model/README.es.md) | Darle a la app de ejemplo un modelo en tu máquina con Compose, y comprobar quién más lo puede llamar | Ecosistema | 45 min | Docker Desktop con Model Runner, 5 GB de disco y 12 GB más para el Lab 6, sin API key |

Los tres pilares, un runtime confiable, un ecosistema confiable y una supply chain confiable, salen de [cómo describe Docker](https://www.docker.com/blog/meet-the-new-docker-built-to-run-on-trust/) la confianza para agentes. Lo que puede venir después está en el [roadmap](ROADMAP.md).

## ¿Es para vos?

- Usás, o querés usar, agentes de código, y te manejás con la terminal y Git.
- No hace falta saber Docker en profundidad. Si los contenedores son nuevos para vos, hacé antes el [Get Started oficial](https://docs.docker.com/get-started/).
- Elegís tu agente: la lección 03 se corrió con Claude Code y con Codex, la 04 con Claude Code. OpenCode todavía no se corrió.
- Los labs se corrieron en Windows 11: las lecciones 01 a 04, 06 a 11 y la extra 12 de verdad, la 05 en parte. La 06 se corrió con un plan pago. Mirá [qué está probado](docs/lab-validation.md). Corridas en macOS y Linux son bienvenidas: mirá [CONTRIBUTING.md](CONTRIBUTING.md).

## Recursos

- El artículo que presenta el curso, en inglés: [4 questions to ask before you trust a coding agent](https://www.linkedin.com/pulse/4-questions-ask-before-you-trust-coding-agent-pablo-piovano-jfjde/) (LinkedIn)
- [Documentación de Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) y [releases](https://github.com/docker/sbx-releases)
- Del blog de Docker: [Docker Sandboxes vs. Containers](https://www.docker.com/blog/docker-sandboxes-vs-containers/) y [Why MicroVMs](https://www.docker.com/blog/why-microvms-the-architecture-behind-docker-sandboxes/)
- [Docker for Local AI Development](https://www.linkedin.com/learning/docker-for-local-ai-app-development-build-lightweight-containerized-ai-applications) de [Rami Krispin](https://www.linkedin.com/in/rami-krispin/) (LinkedIn Learning)
- [AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners) y [MCP for Beginners](https://github.com/microsoft/mcp-for-beginners) de Microsoft, que inspiraron el formato de este curso

## Contribuir

¿Te trabaste en un lab o tenés una pregunta? Preguntá en [Discussions](https://github.com/ppiova/docker-ai-for-beginners/discussions), en español o en inglés.

¿Un comando no anda? Mirá [CONTRIBUTING.md](CONTRIBUTING.md). Lo más útil en este momento son resultados de máquinas reales.

## Autor

Escrito por Pablo Piovano, [Docker Captain](https://www.docker.com/contributors/pablo-piovano/) y [Microsoft MVP](https://mvp.microsoft.com/en-US/mvp/profile/33e06bb6-ccb0-ec11-983f-000d3a1017e3). Conectá en [LinkedIn](https://www.linkedin.com/in/ppiova/) o seguí a [@ppiova](https://github.com/ppiova) en GitHub.

## Licencia

[MIT](LICENSE). Docker y el logo de Docker son marcas comerciales o marcas registradas de Docker, Inc. en Estados Unidos y/o en otros países, y el logo del banner se usa con permiso de Docker. Este es un proyecto independiente de la comunidad. No está afiliado, patrocinado ni avalado por Docker, Inc.
