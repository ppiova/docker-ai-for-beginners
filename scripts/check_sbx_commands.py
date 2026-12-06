"""Check every `sbx ...` command in the course against the installed sbx CLI.

Commands are extracted only from code contexts, never from prose:
  - fenced code blocks and inline `code` spans in Markdown
  - shell scripts (*.sh), ignoring comments
  - indented command examples in YAML comments ("#   sbx env plan")
  - the "run:" lines of trust contracts (*.contract, lesson 11)

For each command it resolves the subcommand path using the subcommands each
group lists in its own `--help`, then checks every flag against that command's
help (plus the global flags). It reports:
  - unknown top-level commands        (e.g. `sbx rn`)
  - unknown subcommands of a group    (e.g. `sbx env plna`, `sbx policy alow`)
  - unknown flags                     (e.g. `sbx run --nmae`)

It only needs the `sbx` CLI installed: no login, no virtualization. One kind of
flag cannot be checked that way, see SIGN_IN_ONLY below.

Usage (from the repository root):
    python3 scripts/check_sbx_commands.py .
"""

import glob
import os
import re
import shlex
import subprocess
import sys
from functools import lru_cache

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
SKIP_FENCES = {"mermaid", "json", "jsonc", "yaml", "yml", "diff", "ini", "dockerfile", "python"}


# Lesson 09 uses `sbx run --model`. That flag is experimental: the help only lists
# it when the feature.model setting is on. This variable turns it on for the help
# calls of this script only, so the check does not depend on the settings of the
# machine it runs on, and changes none of them.
HELP_ENV = {**os.environ, "DOCKER_SANDBOXES_FEATURE_MODEL": "true"}

# That is not enough everywhere. On a machine where `sbx` is not signed in, as in
# CI, the help of 0.55.0 did not list the flag with the variable or with the
# setting on. So for the flags below: when the help lists them they are checked
# like any other, and when it does not they are reported as not checked instead of
# as unknown. Keep this list short: a flag in it can be misspelled only on a
# machine that is not signed in, and only as another flag of this list.
SIGN_IN_ONLY = {("run",): {"--model"}}
NOT_CHECKED: set[str] = set()

# --------------------------------------------------------------------------- CLI help


@lru_cache(None)
def help_text(path: tuple[str, ...], cloud: bool) -> str:
    cmd = ["sbx"] + (["--cloud"] if cloud else []) + list(path) + ["--help"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=HELP_ENV)
    return r.stdout + r.stderr


def subcommands(help_out: str) -> set[str]:
    """Names listed under any '... Commands:' section of a help page."""
    names, in_section = set(), False
    for line in help_out.splitlines():
        if re.match(r"^\S.*Commands:\s*$", line):
            in_section = True
            continue
        if in_section:
            m = re.match(r"^  ([a-z][a-z0-9-]*)\s{2,}\S", line)
            if m:
                names.add(m.group(1))
            elif line.strip() == "" or not line.startswith(" "):
                in_section = False
    return names


def usage_lines(help_out: str) -> list[str]:
    m = re.search(r"^Usage:\n((?:  .*\n?)+)", help_out, re.M)
    return [ln.strip() for ln in m.group(1).splitlines()] if m else []


def requires_subcommand(help_out: str) -> bool:
    """True for pure groups whose every usage line is `... COMMAND`."""
    lines = usage_lines(help_out)
    return bool(lines) and all(ln.endswith(" COMMAND") for ln in lines)


def flags_in_help(text: str) -> set[str]:
    found = set(re.findall(r"(?<![\w-])(--[a-z0-9][a-z0-9-]*)", text))
    found |= set(re.findall(r"(?<![\w-])(-[a-zA-Z])\b", text))
    return found


# --------------------------------------------------------------------- extraction

SEGMENT_SPLIT = re.compile(r"&&|\|\||[|;]|\$\(|\(|\)")


def commands_in_code_line(line: str) -> list[str]:
    line = re.sub(r"^\s*\$\s+", "", line)          # console prompt
    line = re.sub(r"(^|\s)#.*$", "", line)         # trailing shell comment
    out = []
    for seg in SEGMENT_SPLIT.split(line):
        seg = seg.strip()
        seg = re.sub(r"^(?:[A-Z_][A-Z0-9_]*=\S*\s+)+", "", seg)  # VAR=value prefixes
        if seg.startswith("sbx "):
            out.append(seg)
    return out


def extract(path: str):
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"\\\n\s*", " ", text)  # join line continuations
    lines = text.splitlines()
    if path.endswith(".sh"):
        for n, ln in enumerate(lines, 1):
            if not ln.lstrip().startswith("#"):
                for c in commands_in_code_line(ln):
                    yield n, c
    elif path.endswith((".yaml", ".yml")):
        for n, ln in enumerate(lines, 1):
            m = re.match(r"^\s*#\s{2,}(sbx .*)$", ln)
            if m:
                for c in commands_in_code_line(m.group(1)):
                    yield n, c
    elif path.endswith(".contract"):
        for n, ln in enumerate(lines, 1):
            m = re.match(r"^\s*run:\s*(.*)$", ln)
            if m:
                for c in commands_in_code_line(m.group(1)):
                    yield n, c
    else:  # Markdown
        fence = None
        for n, ln in enumerate(lines, 1):
            m = re.match(r"^\s*(```+|~~~+)\s*([\w-]*)", ln)
            if m:
                fence = None if fence is not None else m.group(2).lower()
                continue
            if fence is not None:
                if fence not in SKIP_FENCES:
                    for c in commands_in_code_line(ln):
                        yield n, c
            else:
                for span in re.findall(r"`([^`]+)`", ln):
                    for c in commands_in_code_line(span):
                        yield n, c


# ----------------------------------------------------------------------- checking


def check(raw: str) -> tuple[str, str]:
    try:
        toks = shlex.split(raw)[1:]
    except ValueError:
        toks = raw.split()[1:]
    cloud = "--cloud" in toks
    toks = [t for t in toks if t != "--cloud"]
    if "--" in toks:  # agent arguments
        toks = toks[: toks.index("--")]
    prefix = "sbx --cloud" if cloud else "sbx"

    path: list[str] = []
    for t in toks:
        if t.startswith("-"):
            break
        if t in ("…", "...") or t.startswith("<"):
            break  # documentation placeholder, e.g. `sbx secret …` or `sbx rm <name>`
        h = help_text(tuple(path), cloud)
        if t in subcommands(h):
            path.append(t)
            continue
        if requires_subcommand(h):
            where = " ".join([prefix] + path)
            return where, f"UNKNOWN {'COMMAND' if not path else 'SUBCOMMAND'} '{t}'"
        break  # positional argument of a leaf command (run, exec, rm, ...)
    if not path:
        return prefix, "UNKNOWN COMMAND (none given)" if toks else "OK"

    name = " ".join([prefix] + path)
    check_toks = toks
    if path[-1] == "exec":
        # like `docker exec`: everything after SANDBOX belongs to the inner command
        rest = toks[len(path):]
        pos = [i for i, t in enumerate(rest) if not t.startswith("-")]
        check_toks = toks[: len(path) + pos[0]] if pos else toks
    known = flags_in_help(help_text(tuple(path), cloud)) | flags_in_help(help_text((), cloud))
    hidden = set() if cloud else SIGN_IN_ONLY.get(tuple(path), set()) - known
    bad = []
    for t in check_toks:
        if t.startswith("--"):
            flag = t.split("=")[0]
            if flag in hidden:
                NOT_CHECKED.add(f"{name} {flag}")
            elif flag not in known:
                bad.append(flag)
        elif re.fullmatch(r"-[a-zA-Z]+", t):
            bad += [f"-{ch}" for ch in t[1:] if f"-{ch}" not in known]
    return name, "OK" if not bad else f"UNKNOWN FLAG(S) {bad}"


def main() -> int:
    files = sorted(
        f
        for pattern in ("**/*.md", "**/*.sh", "**/*.yaml", "**/*.yml", "**/*.contract")
        for f in glob.glob(f"{ROOT}/{pattern}", recursive=True)
        if f"{os.sep}scripts{os.sep}" not in f
    )
    print(subprocess.run(["sbx", "version"], capture_output=True, text=True).stdout.strip())
    seen, results = set(), []
    for f in files:
        for lineno, raw in extract(f):
            if raw in seen:
                continue
            seen.add(raw)
            name, status = check(raw)
            results.append((os.path.relpath(f, ROOT), lineno, raw, name, status))

    problems = [r for r in results if r[4] != "OK"]
    for f, lineno, raw, name, status in problems:
        print(f"❌ {f}:{lineno}  `{raw}`  -> {status}")
    print(f"\nChecked {len(results)} distinct commands: "
          f"{len(results) - len(problems)} OK, {len(problems)} problems")
    if NOT_CHECKED:
        print("Not checked, the help hides them when sbx is not signed in:",
              ", ".join(sorted(NOT_CHECKED)))
    paths = sorted({r[3] for r in results if r[4] == "OK"})
    print("Validated command paths:", ", ".join(paths))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
