"""Draw the explanatory pictures of the course: how a sandbox works, the course map,
and one cover per lesson, in English and Spanish.

Every picture is an SVG written by this script, so it can be reviewed in a diff and
redrawn after a wording change. The text in them comes from the lessons themselves
(titles, the "You will" column of the README, and what each lesson needs).

Usage (from the repository root):
    python3 scripts/make_images.py

The social preview (images/social-preview.png) is the SVG of the same name rendered
to PNG, because GitHub only accepts PNG, JPG or GIF there:
    rsvg-convert -w 1280 images/social-preview.svg -o images/social-preview.png
"""

import os
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "Segoe UI, Helvetica, Arial, sans-serif"

# The palette of the banner.
BG = "#123a33"
PANEL = "#18463e"
PANEL2 = "#1f5348"
LINE = "#2f6a5c"
CREAM = "#f4f1e6"
SOFT = "#d7ece4"
MINT = "#9fd3bf"
AMBER = "#f2b84b"
AMBER_SOFT = "#f7dfae"
CORAL = "#ee9a84"
BLUE = "#9cc3ec"
LILAC = "#cdb3ec"
GREY = "#86a89f"


# ---------------------------------------------------------------- primitives

def text(x, y, s, size=20, fill=CREAM, weight=None, anchor=None, italic=False):
    attrs = [f'x="{x}"', f'y="{y}"', f'font-size="{size}"', f'fill="{fill}"']
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if italic:
        attrs.append('font-style="italic"')
    return f'<text {" ".join(attrs)}>{escape(s)}</text>'


def lines(x, y, rows, size=20, fill=CREAM, gap=1.3, **kw):
    return "".join(text(x, y + i * size * gap, r, size, fill, **kw) for i, r in enumerate(rows))


def wrap(s, size, width):
    """Split s into lines that fit width, with a conservative average glyph width."""
    limit = max(1, int(width / (size * 0.56)))
    out, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > limit:
            out.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        out.append(cur)
    return out


def rect(x, y, w, h, fill="none", stroke=None, rx=14, sw=2, dash=None):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"'
    if stroke:
        s += f' stroke="{stroke}" stroke-width="{sw}"'
    if dash:
        s += f' stroke-dasharray="{dash}"'
    return s + "/>"


def path(d, stroke=MINT, sw=3, fill="none", dash=None, cap="round"):
    s = f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}" stroke-linejoin="round"'
    if dash:
        s += f' stroke-dasharray="{dash}"'
    return s + "/>"


def circle(cx, cy, r, fill="none", stroke=MINT, sw=3):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def arrow(x1, y1, x2, y2, color=MINT, sw=3, dash=None, both=False):
    """A straight arrow with its head drawn as a path, so no marker ids are needed."""
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    h = 12

    def head(x, y, ang):
        p1 = (x - h * math.cos(ang - 0.45), y - h * math.sin(ang - 0.45))
        p2 = (x - h * math.cos(ang + 0.45), y - h * math.sin(ang + 0.45))
        return path(f"M{p1[0]:.1f} {p1[1]:.1f}L{x} {y}L{p2[0]:.1f} {p2[1]:.1f}", color, sw)

    out = path(f"M{x1} {y1}L{x2} {y2}", color, sw, dash=dash)
    out += head(x2, y2, a)
    if both:
        out += head(x1, y1, a + math.pi)
    return out


def check(x, y, s=1.0, color=MINT, sw=3.5):
    return path(f"M{x} {y}l{8*s:.1f} {8*s:.1f} {16*s:.1f}-{18*s:.1f}", color, sw)


def cross(x, y, s=1.0, color=CORAL, sw=3.5):
    d = 14 * s
    return path(f"M{x} {y}l{d:.1f} {d:.1f}M{x+d:.1f} {y}l-{d:.1f} {d:.1f}", color, sw)


def svg(w, h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label, {chr(34): "&quot;"})}" font-family="{FONT}">\n'
            f'  <rect width="{w}" height="{h}" fill="{BG}"/>\n  {body}\n</svg>\n')


def write(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(content.encode("utf-8"))
    print("wrote", rel)


# ---------------------------------------------------------------- icons (no text, so one drawing serves both languages)

def robot(cx, cy, s=1.0, color=MINT):
    w, h = 64 * s, 50 * s
    x, y = cx - w / 2, cy - h / 2
    out = rect(x, y, w, h, PANEL2, color, rx=12 * s, sw=3)
    out += circle(cx - 14 * s, cy - 2 * s, 6 * s, color, color, 1)
    out += circle(cx + 14 * s, cy - 2 * s, 6 * s, color, color, 1)
    out += path(f"M{cx-12*s:.1f} {cy+14*s:.1f}h{24*s:.1f}", color, 3)
    out += path(f"M{cx} {y}v-{12*s:.1f}", color, 3)
    out += circle(cx, y - 16 * s, 4.5 * s, color, color, 1)
    return out


def key(x, y, s=1.0, color=AMBER):
    """A key lying flat; (x, y) is the center of its ring."""
    out = circle(x, y, 12 * s, "none", color, 3.5)
    out += path(f"M{x+12*s:.1f} {y}h{38*s:.1f}M{x+40*s:.1f} {y}v{10*s:.1f}M{x+50*s:.1f} {y}v{12*s:.1f}", color, 3.5)
    return out


def globe(cx, cy, r, color=MINT):
    out = circle(cx, cy, r, "none", color, 3)
    out += path(f"M{cx-r} {cy}h{2*r}", color, 2.5)
    out += f'<ellipse cx="{cx}" cy="{cy}" rx="{r*0.45:.1f}" ry="{r}" fill="none" stroke="{color}" stroke-width="2.5"/>'
    return out


def cloud(cx, cy, s=1.0, color=MINT, fill="none"):
    # A 100 x 60 cloud, scaled by k and centered on (cx, cy): left, top and right bumps.
    k = 1.2 * s
    x, y = cx - 50 * k, cy - 30 * k

    def p(a, b):
        return f"{a*k:.1f} {b*k:.1f}"

    d = (f"M{x+20*k:.1f} {y+60*k:.1f}"
         f"a{p(20, 20)} 0 0 1 {p(0, -40)}"
         f"a{p(25, 25)} 0 0 1 {p(45, -12)}"
         f"a{p(18, 18)} 0 0 1 {p(15, 22)}"
         f"a{p(15, 15)} 0 0 1 {p(0, 30)}z")
    return path(d, color, 3, fill=fill)


def terminal(x, y, w, h, color=MINT):
    out = rect(x, y, w, h, PANEL2, color, rx=12, sw=3)
    out += path(f"M{x} {y+30}h{w}", color, 2.5)
    for i in range(3):
        out += circle(x + 18 + i * 16, y + 15, 4, color, color, 1)
    out += path(f"M{x+22} {y+56}l14 12-14 12", color, 3.5)
    out += path(f"M{x+48} {y+82}h30", color, 3.5)
    return out


def git_graph(x, y, s=1.0, color=MINT):
    """Three commits on a line and one on a branch."""
    out = path(f"M{x} {y}h{90*s:.1f}", color, 3)
    out += path(f"M{x+30*s:.1f} {y}q{14*s:.1f} -{34*s:.1f} {44*s:.1f} -{34*s:.1f}h{30*s:.1f}", color, 3)
    for dx in (0, 30, 60, 90):
        out += circle(x + dx * s, y, 7 * s, BG, color, 3)
    out += circle(x + 104 * s, y - 34 * s, 7 * s, BG, color, 3)
    return out


def eye(cx, cy, s=1.0, color=AMBER):
    out = path(f"M{cx-30*s:.1f} {cy}q{30*s:.1f} -{28*s:.1f} {60*s:.1f} 0q-{30*s:.1f} {28*s:.1f} -{60*s:.1f} 0z", color, 3)
    out += circle(cx, cy, 8 * s, color, color, 1)
    return out


def laptop(cx, cy, s=1.0, color=MINT):
    w, h = 110 * s, 70 * s
    out = rect(cx - w / 2, cy - h, w, h, PANEL2, color, rx=8, sw=3)
    out += path(f"M{cx-w/2-16*s:.1f} {cy+10*s:.1f}h{w+32*s:.1f}l-{10*s:.1f}-{10*s:.1f}h-{w+12*s:.1f}z", color, 3)
    return out


def chip(cx, cy, s=1.0, color=MINT):
    a = 30 * s
    out = rect(cx - a, cy - a, 2 * a, 2 * a, PANEL2, color, rx=8, sw=3)
    out += rect(cx - a / 2.2, cy - a / 2.2, a / 1.1, a / 1.1, "none", color, rx=4, sw=2.5)
    for i in (-1, 0, 1):
        o = i * 16 * s
        out += path(f"M{cx+o:.1f} {cy-a:.1f}v-{10*s:.1f}M{cx+o:.1f} {cy+a:.1f}v{10*s:.1f}"
                    f"M{cx-a:.1f} {cy+o:.1f}h-{10*s:.1f}M{cx+a:.1f} {cy+o:.1f}h{10*s:.1f}", color, 2.5)
    return out


def layers(cx, y, color=MINT):
    out = ""
    for i, (w, c) in enumerate(((170, CORAL), (120, AMBER), (70, MINT))):
        yy = y + i * 46
        out += rect(cx - w / 2, yy, w, 30, PANEL2, c, rx=8, sw=3)
    return out


def magnifier(cx, cy, s=1.0, color=AMBER):
    return circle(cx, cy, 20 * s, "none", color, 3.5) + path(f"M{cx+14*s:.1f} {cy+14*s:.1f}l{18*s:.1f} {18*s:.1f}", color, 5)


def clipboard(x, y, color=MINT):
    out = rect(x, y, 150, 190, PANEL2, color, rx=12, sw=3)
    out += rect(x + 45, y - 12, 60, 24, BG, color, rx=6, sw=3)
    rows = ((check, MINT), (cross, CORAL), (None, AMBER))
    for i, (mark, c) in enumerate(rows):
        yy = y + 50 + i * 48
        if mark is check:
            out += check(x + 20, yy - 4, 0.9, c)
        elif mark is cross:
            out += cross(x + 22, yy - 9, 1.0, c)
        else:
            out += circle(x + 30, yy, 9, "none", c, 3.5)
        out += path(f"M{x+58} {yy}h{70 - i*12}", GREY, 3)
    return out


def wrench(cx, cy, s=1.0, color=MINT):
    d = (f"M{cx-34*s:.1f} {cy+34*s:.1f}l{40*s:.1f}-{40*s:.1f}"
         f"a{18*s:.1f} {18*s:.1f} 0 1 1 {16*s:.1f} {16*s:.1f}"
         f"l-{40*s:.1f} {40*s:.1f}z")
    return path(d, color, 3, fill=PANEL2) + circle(cx + 14 * s, cy - 14 * s, 5 * s, BG, color, 2.5)


def boundary(x, y, w, h, color=MINT):
    """The sandbox: a box with a doubled edge, the microVM."""
    return rect(x, y, w, h, PANEL, color, rx=18, sw=3) + rect(x + 7, y + 7, w - 14, h - 14, "none", LINE, rx=13, sw=2)


# ---------------------------------------------------------------- pictograms per lesson, drawn in a 340 x 240 box at (ox, oy)

def picto(n, ox, oy):
    cx, cy = ox + 170, oy + 120
    if n == 0:
        return terminal(ox + 70, oy + 40, 200, 150) + check(ox + 190, oy + 118, 1.2)
    if n == 1:
        out = rect(ox + 40, oy + 70, 120, 100, PANEL2, MINT, rx=10, sw=3)
        for i in range(3):
            out += path(f"M{ox+55} {oy+100+i*24}h90", LINE, 3)
        out += arrow(ox + 165, oy + 120, ox + 222, oy + 120, AMBER)
        out += git_graph(ox + 230, oy + 150, 0.85)
        out += path(f"M{ox+275} {oy+58}l20 34h-40z", AMBER, 3) + path(f"M{ox+275} {oy+72}v8M{ox+275} {oy+86}v1", AMBER, 3.5)
        return out
    if n == 2:
        out = boundary(ox + 20, oy + 40, 170, 160)
        out += robot(ox + 105, oy + 125, 1.0)
        out += arrow(ox + 195, oy + 95, ox + 255, oy + 75)
        out += arrow(ox + 195, oy + 150, ox + 255, oy + 170, CORAL)
        out += globe(ox + 290, oy + 68, 24) + check(ox + 278, oy + 108, 0.8)
        out += globe(ox + 290, oy + 178, 24, CORAL) + cross(ox + 315, oy + 132, 0.8)
        return out
    if n == 3:
        out = boundary(ox + 150, oy + 40, 170, 160)
        out += robot(ox + 235, oy + 125, 1.0)
        out += key(ox + 40, oy + 120, 1.0)
        out += path(f"M{ox+100} {oy+120}h48", AMBER, 3, dash="6 7")
        out += rect(ox + 132, oy + 102, 36, 36, BG, AMBER, rx=18, sw=3)
        out += path(f"M{ox+141} {oy+120}l6 6 11-12", AMBER, 3)
        return out
    if n == 4:
        out = git_graph(ox + 30, oy + 170, 1.0)
        out += eye(ox + 95, oy + 70, 1.0)
        out += boundary(ox + 175, oy + 50, 150, 160)
        out += git_graph(ox + 195, oy + 160, 0.95)
        out += arrow(ox + 170, oy + 100, ox + 140, oy + 82, AMBER, dash="6 7")
        return out
    if n == 5:
        out = rect(ox + 20, oy + 50, 150, 130, PANEL2, MINT, rx=10, sw=3)
        for i, w in enumerate((90, 60, 100, 70)):
            out += path(f"M{ox+40} {oy+82+i*24}h{w}", GREY if i % 2 else MINT, 3)
        out += path(f"M{ox+175} {oy+115}h40", MINT, 3, dash="6 7")
        out += boundary(ox + 220, oy + 55, 110, 120)
        out += robot(ox + 275, oy + 120, 0.8)
        return out
    if n == 6:
        out = cloud(ox + 210, oy + 80, 1.15, MINT, PANEL)
        out += robot(ox + 212, oy + 96, 0.62)
        out += laptop(ox + 95, oy + 190, 0.9)
        out += arrow(ox + 130, oy + 125, ox + 170, oy + 95, AMBER)
        return out
    if n == 7:
        out = cloud(ox + 225, oy + 95, 1.25, BLUE, PANEL)
        out += robot(ox + 228, oy + 112, 0.6, BLUE)
        out += rect(ox + 30, oy + 60, 90, 62, PANEL2, AMBER, rx=8, sw=3)
        out += circle(ox + 55, oy + 91, 10, "none", AMBER, 3) + path(f"M{ox+75} {oy+84}h32M{ox+75} {oy+99}h22", AMBER, 3)
        out += key(ox + 50, oy + 185, 0.9)
        out += path(f"M{ox+32} {oy+208}l72-46", CORAL, 4)
        return out
    if n == 8:
        return layers(ox + 150, oy + 60) + magnifier(ox + 280, oy + 110, 1.2)
    if n == 9:
        out = laptop(ox + 140, oy + 175, 1.3)
        out += chip(ox + 140, oy + 120, 0.8)
        out += boundary(ox + 245, oy + 70, 85, 90)
        out += path(f"M{ox+215} {oy+115}h28", MINT, 3, dash="6 7")
        out += path(f"M{ox+262} {oy+115}l8 8 16-18", MINT, 3.5)
        return out
    if n == 10:
        out = boundary(ox + 170, oy + 40, 160, 160)
        out += robot(ox + 262, oy + 120, 0.95)
        out += rect(ox + 158, oy + 92, 26, 56, BG, MINT, rx=8, sw=3)
        out += wrench(ox + 70, oy + 95, 1.0)
        out += key(ox + 50, oy + 190, 0.8)
        out += path(f"M{ox+118} {oy+120}h38", MINT, 3, dash="6 7")
        return out
    if n == 11:
        return clipboard(ox + 95, oy + 35)
    if n == 12:
        out = laptop(ox + 110, oy + 175, 1.2)
        out += chip(ox + 110, oy + 120, 0.75)
        out += terminal(ox + 210, oy + 70, 120, 100)
        out += path(f"M{ox+170} {oy+120}h36", MINT, 3, dash="6 7")
        out += check(ox + 240, oy + 125, 1.0)
        return out
    return ""


# ---------------------------------------------------------------- content

PILLARS = {
    "start": ({"en": "Start here", "es": "Para empezar"}, GREY),
    "runtime": ({"en": "Trusted runtime", "es": "Runtime confiable"}, MINT),
    "ecosystem": ({"en": "Trusted ecosystem", "es": "Ecosistema confiable"}, BLUE),
    "supply": ({"en": "Trusted supply chain", "es": "Supply chain confiable"}, LILAC),
    "all": ({"en": "All three pillars", "es": "Los tres pilares"}, AMBER),
}
NEEDS = {
    "free": ({"en": "No API key", "es": "Sin API key"}, MINT),
    "account": ({"en": "Agent account", "es": "Cuenta de agente"}, AMBER_SOFT),
    "key": ({"en": "API key", "es": "API key"}, AMBER_SOFT),
    "paid": ({"en": "Paid service", "es": "Servicio pago"}, CORAL),
}

# folder, pillar, needs, short title for the map, full title, "you will"
LESSONS = [
    ("00-setup", "start", "free",
     {"en": "Setup", "es": "Preparación"},
     {"en": "Course Setup", "es": "Preparación del curso"},
     {"en": "Install the tools and run the sample app", "es": "Instalar las herramientas y correr la app de ejemplo"}),
    ("01-agents-act", "start", "free",
     {"en": "Agents act", "es": "Los agentes actúan"},
     {"en": "Agents Act: Why a Container Is Not Enough", "es": "Los agentes actúan: por qué un contenedor no alcanza"},
     {"en": "See, in five experiments, why a container is not enough", "es": "Ver, en cinco experimentos, por qué un contenedor no alcanza"}),
    ("02-first-sandbox", "runtime", "free",
     {"en": "Your first sandbox", "es": "Tu primer sandbox"},
     {"en": "Your First Sandbox", "es": "Tu primer sandbox"},
     {"en": "Look inside a microVM and control its network", "es": "Mirar adentro de una microVM y controlar su red"}),
    ("03-agent-at-work", "runtime", "account",
     {"en": "An agent at work", "es": "Un agente trabajando"},
     {"en": "An Agent at Work", "es": "Un agente trabajando"},
     {"en": "Let an agent work with keys it can't read, and review before you trust", "es": "Dejar que un agente trabaje con claves que no puede leer, y revisar antes de confiar"}),
    ("04-review-its-work", "runtime", "account",
     {"en": "Review its work", "es": "Revisar lo que hizo"},
     {"en": "Review Its Work", "es": "Revisar lo que hizo"},
     {"en": "Keep agents out of your repository with clone mode", "es": "Dejar a los agentes fuera de tu repositorio con clone mode"}),
    ("05-your-editor", "runtime", "key",
     {"en": "Sandboxes with your editor", "es": "Sandboxes con tu editor"},
     {"en": "Sandboxes with Your Editor", "es": "Sandboxes con tu editor"},
     {"en": "Use Zed, VS Code + Cline or Aider with a sandbox", "es": "Usar Zed, VS Code + Cline o Aider con un sandbox"}),
    ("06-cloud", "runtime", "paid",
     {"en": "Cloud Sandboxes", "es": "Cloud Sandboxes"},
     {"en": "Cloud Sandboxes", "es": "Cloud Sandboxes"},
     {"en": "Start on your laptop, finish in the cloud", "es": "Empezar en tu laptop y terminar en la nube"}),
    ("07-azure-foundry", "ecosystem", "paid",
     {"en": "Your model in Azure", "es": "Tu modelo en Azure"},
     {"en": "Your Model in Azure, Without Keys", "es": "Tu modelo en Azure, sin claves"},
     {"en": "Run the agent on a model in Microsoft Foundry, with Entra ID and no API key", "es": "Correr el agente con un modelo en Microsoft Foundry, con Entra ID y sin API key"}),
    ("08-the-image", "supply", "free",
     {"en": "The image", "es": "La imagen"},
     {"en": "The Image", "es": "La imagen"},
     {"en": "Measure three images of the same app, and read a vulnerability scan as a list instead of a score", "es": "Medir tres imágenes de la misma app, y leer un escaneo de vulnerabilidades como una lista y no como un puntaje"}),
    ("09-local-models", "ecosystem", "free",
     {"en": "Local models", "es": "Modelos locales"},
     {"en": "Local Models", "es": "Modelos locales"},
     {"en": "Run the agent on a model on your machine, and prove where the prompt went", "es": "Correr el agente con un modelo en tu máquina, y probar a dónde fue el prompt"}),
    ("10-tools-mcp", "ecosystem", "free",
     {"en": "Tools with MCP", "es": "Herramientas con MCP"},
     {"en": "Tools with MCP", "es": "Herramientas con MCP"},
     {"en": "Give an agent a tool without giving it the token, and choose which tools a sandbox gets", "es": "Darle una herramienta a un agente sin darle el token, y elegir qué herramientas recibe un sandbox"}),
    ("11-capstone", "all", "free",
     {"en": "Your trust contract", "es": "Tu contrato de confianza"},
     {"en": "Capstone: Your Trust Contract", "es": "Capstone: tu contrato de confianza"},
     {"en": "Write what you believe about an agent as claims with checks, prove them, and break them on purpose", "es": "Escribir lo que creés sobre un agente como afirmaciones con comprobaciones, probarlas y romperlas a propósito"}),
]

# Extra lessons come after the capstone: they get a cover, and stay off the course map.
EXTRAS = [
    ("12-app-local-model", "ecosystem", "free",
     {"en": "Your app on a local model", "es": "Tu app con un modelo local"},
     {"en": "Your App on a Local Model", "es": "Tu app con un modelo local"},
     {"en": "Give the sample app a model on your machine with Compose, and check who else can call it", "es": "Darle a la app de ejemplo un modelo en tu máquina con Compose, y comprobar quién más lo puede llamar"}),
]
ALL_LESSONS = LESSONS + EXTRAS

WORD = {
    "lesson": {"en": "LESSON", "es": "LECCIÓN"},
    "you_will": {"en": "You will:", "es": "Vas a:"},
    "course": {"en": "Docker AI for Beginners", "es": "Docker AI for Beginners"},
}


def chip_label(x, y, label, color, size=17):
    w = int(len(label) * size * 0.52) + 30
    hh = size + 16
    return rect(x, y, w, hh, "none", color, rx=hh // 2, sw=2) + text(x + 15, round(y + hh / 2 + size * 0.35), label, size, color), w


def cover(i, lang):
    folder, pillar, needs, _short, title, will = ALL_LESSONS[i]
    W, H = 1280, 400
    body = rect(0, 0, 8, H, PILLARS[pillar][1], rx=0)
    size = 46
    tl = wrap(title[lang], size, 760)
    if len(tl) > 1:
        size = 42
        tl = wrap(title[lang], size, 760)
    wl = wrap(will[lang], 23, 740)
    # Center the block (label, title, "you will", chips) vertically.
    title_y = 62
    will_y = title_y + (len(tl) - 1) * size * 1.18 + 54
    chips_y = will_y + (len(wl) - 1) * 23 * 1.35 + 46
    top = (H - (chips_y + 33 + 20)) / 2 + 20
    body += text(64, round(top), f"{WORD['lesson'][lang]} {i:02d}", 20, MINT, weight="700")
    body += text(64 + len(WORD['lesson'][lang]) * 14 + 60, round(top), WORD["course"][lang], 20, GREY)
    body += lines(64, round(top + title_y), tl, size, CREAM, gap=1.18, weight="700")
    body += lines(66, round(top + will_y), wl, 23, SOFT, gap=1.35)
    cy = round(top + chips_y)
    c1, w1 = chip_label(64, cy, PILLARS[pillar][0][lang], PILLARS[pillar][1])
    c2, _ = chip_label(64 + w1 + 14, cy, NEEDS[needs][0][lang], NEEDS[needs][1])
    body += c1 + c2
    body += rect(880, 60, 360, 280, PANEL, LINE, rx=20, sw=2)
    body += picto(i, 890, 80)
    label = f"{WORD['lesson'][lang].capitalize()} {i:02d}: {title[lang]}. {WORD['you_will'][lang]} {will[lang]}"
    return svg(W, H, label, body)


def course_map(lang):
    W, H = 1280, 580
    title = {"en": "The path: twelve lessons, in order", "es": "El recorrido: doce lecciones, en orden"}[lang]
    body = text(40, 62, title, 32, CREAM, weight="700")
    nw, nh, gx = 180, 168, 24
    rows_y = (110, 330)
    for i, (folder, pillar, needs, short, _t, _w) in enumerate(LESSONS):
        r, c = divmod(i, 6)
        x, y = 40 + c * (nw + gx), rows_y[r]
        color = PILLARS[pillar][1]
        body += rect(x, y, nw, nh, PANEL, LINE, rx=14, sw=2)
        body += rect(x, y, nw, 10, color, rx=5)
        body += text(x + 18, y + 54, f"{i:02d}", 30, color, weight="700")
        body += lines(x + 18, y + 86, wrap(short[lang], 19, nw - 30), 19, CREAM, gap=1.25)
        nlabel, ncolor = NEEDS[needs][0][lang], NEEDS[needs][1]
        body += text(x + 18, y + nh - 18, nlabel, 15, ncolor)
        if c < 5:
            body += path(f"M{x+nw+6} {y+nh/2}l8 8-8 8", GREY, 2.5)
    # From the end of the first row to the start of the second.
    body += path(f"M{40+5*(nw+gx)+nw/2} {rows_y[0]+nh+6}v{(rows_y[1]-rows_y[0]-nh)/2-6}H{40+nw/2}v{(rows_y[1]-rows_y[0]-nh)/2-10}", GREY, 2.5, dash="5 7")
    body += path(f"M{40+nw/2-7} {rows_y[1]-12}l7 8 7-8", GREY, 2.5)
    # Legend.
    lx, ly = 40, 548
    for key_ in ("start", "runtime", "ecosystem", "supply", "all"):
        label, color = PILLARS[key_][0][lang], PILLARS[key_][1]
        body += rect(lx, ly - 14, 16, 16, color, rx=4)
        body += text(lx + 24, ly, label, 17, SOFT)
        lx += 24 + int(len(label) * 17 * 0.56) + 34
    label = title + ". " + "; ".join(f"{i:02d} {l[3][lang]}" for i, l in enumerate(LESSONS))
    return svg(W, H, label, body)


def how_it_works(lang):
    T = {
        "en": dict(
            title="How a sandbox works",
            host="Your machine", vm="Sandbox: its own microVM",
            ws="Your project folder", ws2="the only folder it shares",
            keys="Your real keys", keys2="never enter the sandbox",
            px="Proxy with your network policy", px2="checks every request on the way out", px3="adds your key only for the provider",
            agent="Coding agent", agent2="sudo, packages, Docker: all allowed",
            dock="Its own Docker", dock2="your docker ps stays empty",
            net="Internet", net2="only what the policy allows",
            share=("shared:", "review what it changes"), traffic="all traffic",
            foot="What this does not protect: the shared folder, your data on allowed sites, and what an allowed key can do.",
        ),
        "es": dict(
            title="Cómo funciona un sandbox",
            host="Tu máquina", vm="Sandbox: su propia microVM",
            ws="La carpeta de tu proyecto", ws2="la única que comparte",
            keys="Tus claves reales", keys2="nunca entran al sandbox",
            px="Proxy con tu política de red", px2="revisa cada pedido que sale", px3="agrega tu clave solo para el proveedor",
            agent="Agente de código", agent2="usa sudo, paquetes y Docker",
            dock="Su propio Docker", dock2="tu docker ps sigue vacío",
            net="Internet", net2="solo lo que la política permite",
            share=("compartida:", "revisá lo que cambia"), traffic="todo el tráfico",
            foot="Lo que esto no protege: la carpeta compartida, tus datos en sitios permitidos, y lo que puede hacer una clave permitida.",
        ),
    }[lang]
    W, H = 1280, 620
    b = text(40, 60, T["title"], 32, CREAM, weight="700")
    # Host side.
    b += rect(40, 90, 500, 440, "none", LINE, rx=20, sw=2)
    b += text(64, 126, T["host"], 20, GREY, weight="700")
    b += rect(70, 146, 440, 96, PANEL2, AMBER, rx=14, sw=2.5)
    b += path("M92 176h22l8 9h34v40h-64z", AMBER, 3)
    b += text(176, 186, T["ws"], 21, CREAM, weight="600") + text(176, 216, T["ws2"], 18, SOFT)
    b += rect(70, 270, 440, 130, PANEL2, MINT, rx=14, sw=2.5)
    b += text(92, 308, T["px"], 21, CREAM, weight="600")
    b += check(94, 330, 0.75) + text(126, 346, T["px2"], 18, SOFT)
    b += key(102, 376, 0.55) + text(140, 382, T["px3"], 18, SOFT)
    b += rect(70, 428, 440, 80, PANEL2, AMBER, rx=14, sw=2.5)
    b += key(104, 468, 0.8)
    b += text(176, 462, T["keys"], 21, CREAM, weight="600") + text(176, 490, T["keys2"], 18, SOFT)
    b += path("M290 428v-28", AMBER, 3, dash="5 6")
    # Sandbox side.
    b += boundary(740, 90, 500, 290)
    b += text(768, 128, T["vm"], 20, MINT, weight="700")
    b += rect(770, 148, 440, 96, PANEL2, MINT, rx=14, sw=2.5)
    b += robot(820, 200, 0.7)
    b += text(870, 188, T["agent"], 21, CREAM, weight="600") + text(870, 218, T["agent2"], 18, SOFT)
    b += rect(770, 262, 440, 96, PANEL2, LINE, rx=14, sw=2.5)
    b += rect(797, 292, 46, 36, "none", MINT, rx=6, sw=3) + path("M797 304h46M812 292v36M828 292v36", MINT, 2.5)
    b += text(870, 302, T["dock"], 21, CREAM, weight="600") + text(870, 332, T["dock2"], 18, SOFT)
    # Internet.
    b += rect(740, 420, 500, 110, "none", LINE, rx=20, sw=2)
    b += globe(800, 475, 28)
    b += text(850, 466, T["net"], 21, CREAM, weight="600") + text(850, 496, T["net2"], 18, SOFT)
    b += check(1120, 462, 0.9) + cross(1176, 464, 1.0)
    # Arrows.
    b += arrow(520, 194, 760, 194, AMBER, dash="7 7", both=True)
    b += text(640, 158, T["share"][0], 17, AMBER_SOFT, anchor="middle")
    b += text(640, 180, T["share"][1], 17, AMBER_SOFT, anchor="middle")
    b += arrow(740, 318, 522, 330)
    b += text(640, 304, T["traffic"], 17, SOFT, anchor="middle")
    b += arrow(520, 380, 732, 460)
    # Footer.
    b += rect(40, 552, 1200, 48, PANEL, AMBER, rx=12, sw=2)
    b += path("M66 568l12 20h-24z", AMBER, 2.5) + path("M66 576v5M66 585v.5", AMBER, 3)
    b += text(92, 583, T["foot"], 19, AMBER_SOFT)
    label = f"{T['title']}. {T['host']}: {T['ws']}, {T['px']}, {T['keys']}. {T['vm']}: {T['agent']}, {T['dock']}. {T['foot']}"
    return svg(W, H, label, b)


def social():
    W, H = 1280, 640
    b = text(80, 190, "Docker AI for Beginners", 64, CREAM, weight="700")
    b += text(84, 254, "Give a coding agent autonomy.", 32, SOFT)
    b += text(84, 298, "Then prove what it can and cannot do.", 32, AMBER_SOFT)
    b += boundary(970, 96, 240, 220)
    b += robot(1090, 216, 1.7)
    qs = ["What am I trusting?", "What can the agent see?", "Where can it connect?", "What does this not protect?"]
    for i, q in enumerate(qs):
        x = 80 + (i % 2) * 560
        y = 420 + (i // 2) * 60
        warn = i == 3
        c = AMBER if warn else MINT
        b += rect(x, y - 24, 28, 28, "none", c, rx=6, sw=3)
        b += (path(f"M{x+14} {y-17}v9M{x+14} {y-3}v.5", c, 3.5) if warn else check(x + 6, y - 12, 0.6, c))
        b += text(x + 44, y - 1, q, 28, AMBER_SOFT if warn else SOFT)
    b += text(80, 590, "12 lessons  ·  English and Spanish  ·  most labs need no API key", 24, GREY)
    return svg(W, H, "Docker AI for Beginners. Give a coding agent autonomy, then prove what it can and cannot do.", b)


def main():
    for lang, suffix in (("en", ""), ("es", ".es")):
        write(f"images/how-it-works{suffix}.svg", how_it_works(lang))
        write(f"images/course-map{suffix}.svg", course_map(lang))
        for i, lesson in enumerate(ALL_LESSONS):
            write(f"{lesson[0]}/images/cover{suffix}.svg", cover(i, lang))
    write("images/social-preview.svg", social())


if __name__ == "__main__":
    main()
