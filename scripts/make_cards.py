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
]

W, PAD, LH, FS, BAR = 1040, 28, 26, 16, 44
MONO = "Cascadia Mono, Consolas, Menlo, DejaVu Sans Mono, monospace"
SANS = "Segoe UI, Helvetica, Arial, sans-serif"
COLOR = {"cmd": "#e6edf3", "out": "#9fb0c0", "bad": "#ff8a80", "good": "#7ee0a1", "note": "#6e8fb5"}


def draw(lines, title, caption, lang):
    height = BAR + PAD + sum(LH // 2 if k == "gap" else LH for k, _ in lines) + PAD + 34
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{escape(title)}">',
         f'  <rect width="{W}" height="{height}" rx="12" fill="#0d1117"/>',
         f'  <rect width="{W}" height="{BAR}" rx="12" fill="#161b22"/>',
         f'  <rect y="{BAR - 12}" width="{W}" height="12" fill="#161b22"/>']
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        o.append(f'  <circle cx="{24 + i * 20}" cy="{BAR // 2}" r="6" fill="{c}"/>')
    o.append(f'  <text x="{W // 2}" y="{BAR // 2 + 5}" text-anchor="middle" font-family="{SANS}" font-size="14" fill="#9fb0c0">{escape(title)}</text>')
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
    for path, lines, titles, extra, *day in CARDS:
        day = day[0] if day else DAY
        for lang, suffix in (("en", ""), ("es", ".es")):
            out = os.path.join(ROOT, path.format(suffix))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(draw(lines, titles[lang], WHEN[lang].format(day[lang]) + extra[lang], lang))
            print(os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
