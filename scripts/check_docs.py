#!/usr/bin/env python3
"""Check the course docs. Standard library only.

  1. Relative links and #anchors in every Markdown file resolve.
  2. README.md and README.es.md of a lesson contain the same shell/YAML commands
     (comments and <placeholders> may be translated).

Usage (from the repository root): python3 scripts/check_docs.py
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^ {0,3}(`{3,})(\w*)[^\n]*\n(.*?)^ {0,3}\1`*\s*$", re.M | re.S)
LINK = re.compile(r"\]\(([^()\s]+(?:\([^()]*\)[^()\s]*)?)\)")


def read(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def anchors(path):
    """GitHub-style heading slugs."""
    seen, out = {}, set()
    for title in re.findall(r"^#{1,6} +(.+?) *$", FENCE.sub("", read(path)), re.M):
        title = re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", re.sub(r"[*`]", "", title).lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        out.add(f"{slug}-{n}" if n else slug)
    return out


def commands(path):
    lines = []
    for _, lang, body in FENCE.findall(read(path)):
        if lang in ("bash", "powershell", "yaml"):
            for line in body.splitlines():
                line = re.sub(r"<[^<>]+>", "<x>", re.sub(r"(^|\s)#.*$", "", line)).strip()
                if line:
                    lines.append(re.sub(r"\s+", " ", line))
    return lines


def main():
    errors, links = [], 0
    for md in sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.relative_to(ROOT).parts):
        for target in LINK.findall(FENCE.sub("", read(md))):
            if re.match(r"[a-z][a-z0-9+.-]*:", target):
                continue
            links += 1
            file, _, frag = target.partition("#")
            dest = (md.parent / file).resolve() if file else md
            where = f"{md.relative_to(ROOT)} -> {target}"
            if not dest.exists():
                errors.append(f"broken link: {where}")
            elif frag:
                page = dest / "README.md" if dest.is_dir() else dest
                if page.suffix == ".md" and frag not in anchors(page):
                    errors.append(f"broken anchor: {where}")
    pairs = 0
    for es in sorted(ROOT.rglob("README.es.md")):
        pairs += 1
        a, b = commands(es.with_name("README.md")), commands(es)
        if a != b:
            diff = next((x for x in zip(a, b) if x[0] != x[1]), (f"{len(a)} lines", f"{len(b)} lines"))
            errors.append(f"EN/ES commands differ: {es.relative_to(ROOT)}: {diff[0]!r} vs {diff[1]!r}")
    print(f"{links} relative links, {pairs} EN/ES pairs checked, {len(errors)} problem(s)")
    print("\n".join(errors))
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
