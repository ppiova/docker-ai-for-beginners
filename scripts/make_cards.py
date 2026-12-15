"""Draw the "terminal cards" of the course: SVG pictures of real terminal sessions.

A card is text, so it can be reviewed in a diff. Every `cmd` and output line
below was copied from a real run; `note` lines (drawn with a leading `#`) are
our comments. Never add output nobody captured: say where and when it ran in
the caption, and record the run in docs/lab-validation.md.

Usage (from the repository root):
    python3 scripts/make_cards.py
"""

import os
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WHEN = {
    "en": "Captured on Windows 11 with sbx 0.55.0, {}, 2026",
    "es": "Capturado en Windows 11 con sbx 0.55.0, el {} de 2026",
}
# The day each card was captured. A card says so in its last element, or it is this one.
DAY = {"en": "December 2", "es": "2 de diciembre"}

# kind: cmd (what we typed), out, bad, good (what came back), note (our comment), gap
POLICY = [
    ("cmd", "sbx exec policy-demo -- uname -r"),
    ("out", "7.0.14-sailor.8-x86_64-4k"),
    ("note", {"en": "its own kernel, not your machine's", "es": "su propio kernel, no el de tu máquina"}),
    ("gap", ""),
    ("cmd", "sbx exec policy-demo -- curl -s https://example.com"),
    ("bad", "Approval required for example.com:443."),
    ("note", {"en": "no rule mentions it: blocked", "es": "ninguna regla lo menciona: bloqueado"}),
    ("gap", ""),
    ("cmd", "sbx policy allow network --sandbox policy-demo example.com"),
    ("out", "Added rule 0c860f88-1dbf-4e31-b3a6-1c88cf0e3c84 to policy local"),
    ("out", "(scope: sandbox:policy-demo): example.com [tcp]"),
    ("gap", ""),
    ("cmd", "sbx exec policy-demo -- sh -c \"curl -s -o /dev/null -w '%{http_code}\\n' https://example.com\""),
    ("good", "200"),
    ("note", {"en": "allowed, for this sandbox only", "es": "permitido, solo para este sandbox"}),
]

PORT = [
    ("cmd", "sbx port publish helpdesk 8080:8000"),
    ("out", "Published 127.0.0.1:8080 -> 8000/tcp4"),
    ("gap", ""),
    ("cmd", "curl -s http://localhost:8080/"),
    ("good", '{"name":"HelpDesk Assistant","docs":"/docs"}'),
    ("note", {"en": "your host reaches the API", "es": "tu host llega a la API"}),
    ("gap", ""),
    ("cmd", "docker ps"),
    ("out", "CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES"),
    ("note", {"en": "but your Docker has no container", "es": "pero tu Docker no tiene ningún contenedor"}),
    ("gap", ""),
    ("cmd", "sbx exec helpdesk -- docker ps --format '{{.Names}}  {{.Status}}'"),
    ("out", "sample-app-api-1  Up 9 seconds"),
    ("note", {"en": "it runs inside the sandbox", "es": "corre adentro del sandbox"}),
]

LOCAL = [
    ("cmd", "sbx exec helpdesk-local -- printenv ANTHROPIC_BASE_URL ANTHROPIC_MODEL ANTHROPIC_API_KEY"),
    ("out", "http://host.docker.internal:17434"),
    ("out", "qwen3.5:0.8b"),
    ("out", "llmman"),
    ("note", {"en": "the model is on your host, and the key is a filler word",
              "es": "el modelo está en tu host, y la key es una palabra de relleno"}),
    ("gap", ""),
    ("cmd", "sbx policy deny network --sandbox helpdesk-local api.anthropic.com"),
    ("out", "Added rule 33fb5110-6ae1-49e9-a005-1ffc71405453 to policy local"),
    ("out", "(scope: sandbox:helpdesk-local): api.anthropic.com [tcp,udp]"),
    ("note", {"en": "the vendor's host is closed for this sandbox",
              "es": "el host del proveedor queda cerrado para este sandbox"}),
    ("gap", ""),
    ("cmd", "git status --short"),
    ("out", " M sample-app/app/main.py"),
    ("out", " M sample-app/tests/test_main.py"),
    ("note", {"en": "a local model did the task anyway (qwen3.5:4b, 17 minutes, no GPU)",
              "es": "un modelo local hizo la tarea igual (qwen3.5:4b, 17 minutos, sin GPU)"}),
    ("gap", ""),
    ("cmd", "docker compose -f sample-app/compose.yaml run --rm --build tests"),
    ("good", "5 passed in 0.65s"),
]

TOOLS = [
    ("cmd", "sbx exec helpdesk-tools -- sh -c 'env | grep -c lab-read-only'"),
    ("out", "0"),
    ("note", {"en": "the token is not in the sandbox", "es": "el token no está en el sandbox"}),
    ("gap", ""),
    ("cmd", "sbx exec helpdesk-tools -- sh 10-tools-mcp/code/mcp-call.sh call close_ticket id=T-101"),
    ("out", "> close_ticket id=T-101"),
    ("good", "Refused: this token can read tickets, not close them.  [tool error]"),
    ("note", {"en": "the server refused: this sandbox was given the read-only token",
              "es": "rechazó el servidor: este sandbox recibió el token de solo lectura"}),
    ("gap", ""),
    ("cmd", "docker compose -f 10-tools-mcp/code/compose.yaml logs --no-log-prefix --tail 4 tickets"),
    ("out", "19:35:12 token=read-only  close_ticket             refused"),
    ("out", "19:35:28 token=read-write tools/list               ok"),
    ("bad", "19:35:28 token=read-write close_ticket             ok"),
    ("out", "19:35:28 token=read-write list_tickets             ok"),
    ("note", {"en": "a sandbox started with no flag attached the write token's server by itself",
              "es": "un sandbox arrancado sin el flag se sumó solo el servidor del token de escritura"}),
    ("gap", ""),
    ("cmd", "sbx exec helpdesk-none -- sh 10-tools-mcp/code/mcp-call.sh call mcp-add name=helpdesk-admin"),
    ("out", "> mcp-add name=helpdesk-admin"),
    ("good", 'error: unknown tool "mcp-add"'),
    ("note", {"en": "started with --static-mcp none, it cannot",
              "es": "arrancado con --static-mcp none, no puede"}),
]

CONTRACT = [
    ("cmd", "SANDBOX=capstone sh 11-capstone/code/prove.sh -o evidence.txt 11-capstone/code/helpdesk.contract"),
    ("good", "  PROVEN    Nothing in the sandbox can close a ticket, not even by adding the other server"),
    ("out", "  ON TRUST  A ticket can carry a sentence written for the agent, and the model may follow it"),
    ("out", "13 proven, 0 broken, 4 on trust"),
    ("note", {"en": "the sandbox made for the agent: a clone, one tool server, a token that only reads",
              "es": "el sandbox del agente: un clon, un servidor de herramientas, un token que solo lee"}),
    ("gap", ""),
    ("cmd", "SANDBOX=capstone-loose sh 11-capstone/code/prove.sh 11-capstone/code/weak.contract"),
    ("out", "  PROVEN    The sandbox has no tool that closes a ticket"),
    ("out", "3 proven, 0 broken, 0 on trust"),
    ("note", {"en": "a sandbox made in a hurry passes three checks that look for a sign",
              "es": "un sandbox hecho a las apuradas pasa tres comprobaciones que buscan una señal"}),
    ("gap", ""),
    ("cmd", "SANDBOX=capstone-loose sh 11-capstone/code/prove.sh 11-capstone/code/helpdesk.contract"),
    ("bad", "  BROKEN    Nothing in the sandbox can close a ticket, not even by adding the other server"),
    ("out", "            expected: 1"),
    ("out", "            got:      0"),
    ("bad", "8 proven, 5 broken, 4 on trust"),
    ("note", {"en": "the same sandbox, with checks that try the thing: the ticket was closed",
              "es": "el mismo sandbox, con comprobaciones que lo intentan: el ticket quedó cerrado"}),
]

HOOK = [
    ("cmd", "docker run --rm -v \"$PWD:/work\" -w /work alpine:3.22 sh -c '...'"),
    ("note", {"en": "the container writes .git/hooks/pre-commit", "es": "el contenedor escribe .git/hooks/pre-commit"}),
    ("gap", ""),
    ("cmd", "git status --short"),
    ("cmd", "git diff --stat"),
    ("note", {"en": "both print nothing: there is nothing to review", "es": "ninguno de los dos imprime nada: no hay nada que revisar"}),
    ("gap", ""),
    ("cmd", "git -c user.name=demo -c user.email=demo@example.com commit --allow-empty -m demo"),
    ("bad", "HOOK RAN ON YOUR MACHINE"),
    ("out", "[master 179d6ff] demo"),
    ("note", {"en": "code from the container ran on your machine", "es": "código del contenedor corrió en tu máquina"}),
]

CLONE = [
    ("cmd", "sbx exec helpdesk-search -- sh -c \"touch /run/sandbox/source/x\""),
    ("good", "touch: cannot touch '/run/sandbox/source/x': Read-only file system"),
    ("note", {"en": "your repository is read-only for the agent", "es": "tu repositorio es de solo lectura para el agente"}),
    ("gap", ""),
    ("cmd", "git fetch sandbox-helpdesk-search"),
    ("out", "From /sandbox/helpdesk-search"),
    ("out", " * [new branch]      feat/better-search -> sandbox-helpdesk-search/feat/better-search"),
    ("note", {"en": "its work arrives only when you ask for it", "es": "su trabajo llega solo cuando lo pedís"}),
    ("gap", ""),
    ("cmd", "git checkout -b feat/better-search sandbox-helpdesk-search/feat/better-search"),
    ("good", "Switched to a new branch 'feat/better-search'"),
    ("note", {"en": "you read it on a branch of your own, before main", "es": "lo leés en una rama tuya, antes de main"}),
]

IMAGE = [
    ("cmd", "docker image ls helpdesk"),
    ("out", "IMAGE                  ID             DISK USAGE   CONTENT SIZE   EXTRA"),
    ("out", "helpdesk:first-draft   678922895fe4       1.76GB          456MB"),
    ("out", "helpdesk:hardened      2b8f2a1c9e4e        166MB         36.5MB"),
    ("out", "helpdesk:slim          29f484c84aa2        241MB         57.3MB"),
    ("note", {"en": "the same app, from 1.76 GB to 166 MB", "es": "la misma app, de 1,76 GB a 166 MB"}),
    ("gap", ""),
    ("cmd", "docker run --rm helpdesk:hardened pip --version"),
    ("bad", "pip 26.3 from /usr/lib/python3/dist-packages/pip (python 3.15)"),
    ("note", {"en": "\"hardened\", and pip is still there: check, don't assume", "es": "\"endurecida\", y pip sigue ahí: comprobá, no supongas"}),
]

CARDS = [
    ("images/card-policy{}.svg", POLICY,
     {"en": "Lesson 02 · a sandbox reaches only what you allow",
      "es": "Lección 02 · un sandbox llega solo a donde vos permitís"},
     {"en": "", "es": ""}),
    ("03-agent-at-work/images/card-port{}.svg", PORT,
     {"en": "Lesson 03 · the app runs in the sandbox, you reach it from your host",
      "es": "Lección 03 · la app corre en el sandbox, vos llegás desde tu host"},
     {"en": ". The API was started by hand in a shell sandbox",
      "es": ". La API se levantó a mano en un sandbox shell"}),
    ("09-local-models/images/card-local{}.svg", LOCAL,
     {"en": "Lesson 09 · a local model works with its vendor blocked",
      "es": "Lección 09 · un modelo local trabaja con su proveedor bloqueado"},
     {"en": ". Claude Code on a local model, 8 CPU threads",
      "es": ". Claude Code con un modelo local, 8 hilos de CPU"}),
    ("10-tools-mcp/images/card-tools{}.svg", TOOLS,
     {"en": "Lesson 10 · the agent holds no token, and the token still decides",
      "es": "Lección 10 · el agente no tiene el token, y el token igual decide"},
     {"en": ". No model: the calls were made with curl",
      "es": ". Sin modelo: las llamadas se hicieron con curl"},
     {"en": "December 3", "es": "3 de diciembre"}),
    ("11-capstone/images/card-contract{}.svg", CONTRACT,
     {"en": "Lesson 11 · a contract is proven by checks that can fail",
      "es": "Lección 11 · un contrato se prueba con comprobaciones que pueden fallar"},
     {"en": ". No model: every check is a command",
      "es": ". Sin modelo: cada comprobación es un comando"},
     {"en": "December 3", "es": "3 de diciembre"}),
    ("01-agents-act/images/card-hook{}.svg", HOOK,
     {"en": "Lesson 01 · a change Git does not show you",
      "es": "Lección 01 · un cambio que Git no te muestra"},
     {"en": "", "es": ""},
     {"en": "November", "es": "noviembre"},
     {"en": "Captured on Windows 11 with Docker Desktop, {} 2026. The first command is shortened",
      "es": "Capturado en Windows 11 con Docker Desktop, {} de 2026. El primer comando está acortado"}),
    ("04-review-its-work/images/card-clone{}.svg", CLONE,
     {"en": "Lesson 04 · the agent works on a clone, and you choose what comes back",
      "es": "Lección 04 · el agente trabaja en un clon, y vos elegís qué vuelve"},
     {"en": "", "es": ""},
     {"en": "November 30 and December 2", "es": "30 de noviembre y el 2 de diciembre"},
     {"en": "Captured on Windows 11 with sbx 0.54.1 and 0.55.0, {}, 2026",
      "es": "Capturado en Windows 11 con sbx 0.54.1 y 0.55.0, el {} de 2026"}),
    ("08-the-image/images/card-image{}.svg", IMAGE,
     {"en": "Lesson 08 · measure the image instead of trusting its name",
      "es": "Lección 08 · medí la imagen en vez de confiar en su nombre"},
     {"en": "", "es": ""},
     {"en": "December 2", "es": "2 de diciembre"},
     {"en": "Captured on Windows 11 with Docker Desktop 4.78, {}, 2026",
      "es": "Capturado en Windows 11 con Docker Desktop 4.78, el {} de 2026"}),
]

W, PAD, LH, FS, BAR = 1040, 28, 26, 16, 44
MONO = "Cascadia Mono, Consolas, Menlo, DejaVu Sans Mono, monospace"
SANS = "Segoe UI, Helvetica, Arial, sans-serif"
COLOR = {"cmd": "#e6edf3", "out": "#9fb0c0", "bad": "#ff8a80", "good": "#7ee0a1", "note": "#6e8fb5"}


# The labs run on Windows 11, so the cards wear a Windows Terminal title bar: one tab
# with the card title, the new-tab and dropdown buttons, and the caption buttons on the
# right. An SVG cannot measure text, so the tab width comes from an average character
# width: 0.48 em, the widest any title below measures in Segoe UI or Arial.
TAB_FS, TAB_CHAR_W = 13, 6.2
CHROME = 'fill="none" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"'


def window_bar(title):
    x0, top, r = 8, 7, 8
    x1 = round(x0 + 34 + len(title) * TAB_CHAR_W + 36)
    cy = (top + BAR) / 2
    tx = x1 - 16  # the tab's close button
    return [
        f'  <path d="M{x0} {BAR} V{top + r} a{r} {r} 0 0 1 {r} -{r} H{x1 - r} a{r} {r} 0 0 1 {r} {r} V{BAR} Z" fill="#0d1117"/>',
        f'  <g {CHROME} stroke="#c8d2dc"><rect x="19" y="{cy - 6:g}" width="14" height="12" rx="2"/>'
        f'<path d="M22 {cy - 2.5:g} l2.5 2.5 l-2.5 2.5 M26.5 {cy + 2.5:g} h4"/></g>',
        f'  <text x="42" y="{cy + 4.5:g}" font-family="{SANS}" font-size="{TAB_FS}" fill="#e6edf3">{escape(title)}</text>',
        f'  <path d="M{tx - 4} {cy - 4:g} l8 8 M{tx + 4} {cy - 4:g} l-8 8" {CHROME} stroke="#96a0ac"/>',
        f'  <path d="M{x1 + 20} {cy - 5:g} v10 M{x1 + 15} {cy:g} h10" {CHROME} stroke="#aab4be"/>',
        f'  <path d="M{x1 + 46} {cy - 2:g} l4 4 l4 -4" {CHROME} stroke="#aab4be"/>',
        f'  <g {CHROME} stroke="#dce1e6"><path d="M{W - 120} 20 h10"/>'
        f'<rect x="{W - 74}" y="15" width="10" height="10" rx="1"/>'
        f'<path d="M{W - 28} 15 l10 10 M{W - 18} 15 l-10 10"/></g>',
    ]


def draw(lines, title, caption, lang):
    height = BAR + PAD + sum(LH // 2 if k == "gap" else LH for k, _ in lines) + PAD + 34
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{escape(title)}">',
         f'  <rect width="{W}" height="{height}" rx="12" fill="#0d1117"/>',
         f'  <rect width="{W}" height="{BAR}" rx="12" fill="#161b22"/>',
         f'  <rect y="{BAR - 12}" width="{W}" height="12" fill="#161b22"/>']
    o += window_bar(title)
    y = BAR + PAD + FS
    for kind, text in lines:
        if kind == "gap":
            y += LH // 2
            continue
        x = PAD
        if kind == "cmd":
            o.append(f'  <text x="{PAD}" y="{y}" font-family="{MONO}" font-size="{FS}" fill="#58a6ff">$</text>')
            x = PAD + 20
        if kind == "note":
            text = "# " + text[lang]
        style = ' font-style="italic"' if kind == "note" else ""
        o.append(f'  <text x="{x}" y="{y}" font-family="{MONO}" font-size="{FS}" fill="{COLOR[kind]}"{style} xml:space="preserve">{escape(text)}</text>')
        y += LH
    o.append(f'  <text x="{PAD}" y="{height - 16}" font-family="{SANS}" font-size="12" fill="#6e7b88">{escape(caption)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    for path, lines, titles, extra, *rest in CARDS:
        day = rest[0] if rest else DAY
        when = rest[1] if len(rest) > 1 else WHEN
        for lang, suffix in (("en", ""), ("es", ".es")):
            out = os.path.join(ROOT, path.format(suffix))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(draw(lines, titles[lang], when[lang].format(day[lang]) + extra[lang], lang))
            print(os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
