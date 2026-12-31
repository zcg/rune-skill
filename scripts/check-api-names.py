#!/usr/bin/env python3
"""Verify API names and example paths used in the rune skill against a rune source tree.

Usage:
    python3 check-api-names.py [RUNE_ROOT]
    python3 check-api-names.py --print-root [RUNE_ROOT]
    python3 check-api-names.py --app <file.rs> [RUNE_ROOT]   # preflight an app's token paths

RUNE_ROOT resolution order (first existing match wins):
  1. CLI argument
  2. $RUNE_ROOT environment variable
  3. local-repo.txt in the skill directory (one path per line, gitignored)
  4. current directory or its ancestors containing crates/rune/Cargo.toml
  5. Cargo git checkouts: $CARGO_HOME/git/checkouts/rune-*/...
  6. Cargo registry source snapshots: $CARGO_HOME/registry/src/*/rune-ui-*

Source of truth is the checkout's Rust source + docs/api-index.md (generated from source). Names
missing from the index are searched in source as `fn <name>`: found -> warning (stale index /
macro-generated, verify in source); not found anywhere -> error. Referenced example paths are
checked for existence when the examples directories are present, and in a git checkout they must
also be tracked by git (a local-only example is an error).

Module-qualified token paths (`tok::`, `motion::`, `radius::`, `type_::`, `space::`, `Spring::`) are
checked against the defining source: `crates/rune-core/src/tok.rs` (closed token modules),
`crates/rune-motion/src/tokens.rs` (`pub use tokens as motion`) and `crates/rune-motion/src/spring.rs`
(associated consts on `Spring`). `--app <file.rs>` runs only this token check against an app source
file, so a made-up path like `motion::BOUNCY` (it is `Spring::BOUNCY`) is caught before the slow
first Rune build.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIRS = [
    "crates/rune-el/src",
    "crates/rune-host/src",
    "crates/rune-runtime/src",
    "crates/rune/src",
    "crates/rune-kit-core/src",
    "crates/rune-headless/src",
]

def cargo_home() -> Path:
    return Path(os.environ.get("CARGO_HOME", str(Path.home() / ".cargo"))).expanduser()

def candidate_roots(cli_arg: str | None):
    if cli_arg:
        yield Path(cli_arg).expanduser()
    env = os.environ.get("RUNE_ROOT")
    if env:
        yield Path(env).expanduser()
    local = SKILL_DIR / "local-repo.txt"
    if local.is_file():
        for line in local.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                yield Path(line).expanduser()
    try:
        cwd = Path.cwd().resolve()
        for d in (cwd, *cwd.parents):
            yield d
    except OSError:
        pass
    ch = cargo_home()
    for pat in ("git/checkouts/rune-*/*", "git/checkouts/rune-*/*/*", "git/checkouts/rune*/*"):
        for p in sorted(ch.glob(pat), reverse=True):
            yield p
    reg = ch / "registry" / "src"
    if reg.is_dir():
        for p in sorted(reg.glob("*/rune-ui-*"), reverse=True):
            yield p

def classify(path: Path):
    try:
        path = path.resolve()
    except OSError:
        return None
    if (path / "crates" / "rune" / "Cargo.toml").is_file():
        return path, "checkout"
    if (path / "Cargo.toml").is_file() and (path / "src" / "lib.rs").is_file() and path.name.startswith("rune-ui-"):
        return path, "registry"
    return None

def resolve_root(cli_arg: str | None):
    for cand in candidate_roots(cli_arg):
        hit = classify(cand)
        if hit:
            return hit
    return None, None

def source_files(root: Path):
    for rel in SOURCE_DIRS:
        base = root / rel
        if base.is_dir():
            yield from base.rglob("*.rs")
    # cargo registry snapshot: flattened crates next to the rune-ui crate
    if root.name.startswith("rune-ui-") and root.parent.is_dir():
        for crate_dir in root.parent.glob("rune-ui-*"):
            if crate_dir.is_dir():
                yield from crate_dir.rglob("*.rs")

def load_docs():
    docs = [SKILL_DIR / "SKILL.md"] + sorted((SKILL_DIR / "references").glob("*.md"))
    return [(doc, doc.read_text(encoding="utf-8").splitlines()) for doc in docs]


# Module-qualified token paths: closed lists in source, not method names in docs/api-index.md.
TOKEN_RE = re.compile(r"\b(tok|motion|radius|type_|space|Spring)::([A-Za-z_][A-Za-z0-9_]*)")
PUB_NAMES_RE = re.compile(r"^pub (?:const|fn|mod|struct|enum|trait|type|union)\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE)

def brace_block(text: str, header_re: str) -> str:
    """Body of the first `header { ... }` block (brace-matched), or "" when absent."""
    m = re.search(header_re + r"\s*\{", text)
    if not m:
        return ""
    i, depth = m.end(), 1
    while i < len(text) and depth:
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[m.end():i - 1]

def load_token_tables(root: Path) -> dict[str, set[str]]:
    """Public names reachable through `tok::`, `motion::`, `radius::`, `type_::`, `space::`, `Spring::`."""
    tables: dict[str, set[str]] = {}
    tok_rs = root / "crates" / "rune-core" / "src" / "tok.rs"
    if tok_rs.is_file():
        text = tok_rs.read_text(encoding="utf-8", errors="replace")
        tables["tok"] = set(PUB_NAMES_RE.findall(text))
        for module in ("motion", "space", "radius", "type_"):
            body = brace_block(text, r"\bpub mod\s+" + re.escape(module))
            tables.setdefault(module, set()).update(PUB_NAMES_RE.findall(body))
    tokens_rs = root / "crates" / "rune-motion" / "src" / "tokens.rs"
    if tokens_rs.is_file():
        text = tokens_rs.read_text(encoding="utf-8", errors="replace")
        tables.setdefault("motion", set()).update(PUB_NAMES_RE.findall(text))
    spring_rs = root / "crates" / "rune-motion" / "src" / "spring.rs"
    if spring_rs.is_file():
        text = spring_rs.read_text(encoding="utf-8", errors="replace")
        body = brace_block(text, r"\bimpl\s+Spring\b")
        tables["Spring"] = set(PUB_NAMES_RE.findall(body))
    return tables

def check_tokens(tables: dict[str, set[str]], text: str, label: str):
    """(path, location) for every `module::NAME` whose module is known but NAME is not in it."""
    bad = []
    if not tables:
        return bad
    for lineno, line in enumerate(text.splitlines(), 1):
        for module, name in TOKEN_RE.findall(line):
            if name.endswith("_") or name == "x":
                continue
            allowed = tables.get(module)
            if allowed and name not in allowed:
                bad.append((f"{module}::{name}", f"{label}:{lineno}"))
    return bad

def git_tracked_examples(root: Path) -> set:
    """Example directory names tracked by git in the checkout; empty when not a git repo."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "examples"],
            capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if out.returncode != 0:
        return set()
    dirs = set()
    for line in out.stdout.splitlines():
        parts = line.split("/")
        if len(parts) >= 2 and parts[0] == "examples" and parts[1]:
            dirs.add(parts[1])
    return dirs


def main() -> int:
    raw = sys.argv[1:]
    print_root = "--print-root" in raw
    app_file = None
    if "--app" in raw:
        i = raw.index("--app")
        if i + 1 < len(raw):
            app_file = raw[i + 1]
            del raw[i:i + 2]
        else:
            del raw[i:i + 1]
    args = [a for a in raw if a != "--print-root"]
    cli_arg = args[0] if args else None
    root, kind = resolve_root(cli_arg)
    if root is None:
        msg = (
            "No Rune source tree found.\n"
            "Provide a checkout path as an argument or in $RUNE_ROOT, save one to\n"
            "  " + str(SKILL_DIR / "local-repo.txt") + "\n"
            "or clone one: git clone --depth 1 --branch dev https://github.com/anomalyco/rune <dir>"
        )
        print(msg, file=sys.stderr)
        return 2
    if print_root:
        print(root)
        return 0
    token_tables = load_token_tables(root)
    if app_file is not None:
        app_path = Path(app_file)
        if not app_path.is_file():
            print(f"app file not found: {app_path}", file=sys.stderr)
            return 2
        if not token_tables:
            print("no token tables found in this source snapshot; token preflight skipped")
            return 0
        text = app_path.read_text(encoding="utf-8", errors="replace")
        bad = check_tokens(token_tables, text, str(app_path))
        checked = len(TOKEN_RE.findall(text))
        for name, loc in bad:
            print(f"MISSING TOKEN {name}  <- {loc}")
        if bad:
            print(f"token preflight: {len(bad)} bad of {checked} qualified token paths in {app_path}")
            return 1
        print(f"token preflight OK: {checked} qualified token paths in {app_path}")
        return 0
    index = root / "docs" / "api-index.md"
    known = set()
    pat = re.compile(r"^- `((?:El|Cx|Tx|App|AppSpec)::[A-Za-z0-9_]+|AppSpec\.[A-Za-z0-9_]+)")
    if index.is_file():
        for line in index.read_text(encoding="utf-8", errors="replace").splitlines():
            m = pat.match(line)
            if m:
                known.add(m.group(1))
        print(f"source: {root} ({kind}); index entries: {len(known)}")
    else:
        print(f"source: {root} ({kind}); no docs/api-index.md -> source-only verification")

    used, example_dirs, kit_examples, rune_examples = {}, set(), set(), set()
    ref = re.compile(r"`((?:El|Cx|Tx|App|AppSpec)::[A-Za-z0-9_]+|AppSpec\.[A-Za-z0-9_]+)")
    ex_dir = re.compile(r"(?<![A-Za-z0-9_/-])examples/([A-Za-z0-9_-]+)")
    kit_ex = re.compile(r"crates/rune-kit/examples/([a-z0-9_]+\.rs)")
    rune_ex = re.compile(r"crates/rune/examples/([a-z0-9_]+\.rs)")
    docs = load_docs()
    token_missing = []
    for doc, lines in docs:
        token_missing += check_tokens(token_tables, "\n".join(lines), str(doc.relative_to(SKILL_DIR)))
        for lineno, line in enumerate(lines, 1):
            loc = f"{doc.relative_to(SKILL_DIR)}:{lineno}"
            for name in ref.findall(line):
                if name.endswith("_") or name.split("::")[-1].split(".")[-1] == "x":
                    continue
                used.setdefault(name, []).append(loc)
            for m in ex_dir.finditer(line):
                end = m.end()
                if line[end:end + 3] == ".md" or m.group(1) in {"benches", "bin", "README"}:
                    continue
                example_dirs.add((m.group(1), loc))
            for m in kit_ex.findall(line):
                kit_examples.add((m, loc))
            for m in rune_ex.findall(line):
                rune_examples.add((m, loc))

    missing, source_only = [], []
    src_cache = None
    for name in sorted(used):
        if name in known:
            continue
        if src_cache is None:
            src_cache = []
            for rs in source_files(root):
                try:
                    src_cache.append(rs.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
        method = name.split("::")[-1].split(".")[-1]
        pat_src = re.compile(r"\bfn\s+" + re.escape(method) + r"\b")
        if any(pat_src.search(text) for text in src_cache):
            source_only.append((name, used[name]))
        else:
            missing.append((name, used[name]))

    # Crate names: backticked `rune-*` names must be real workspace packages (or known aliases).
    crate_allow = {"rune-ui", "rune-rs", "rune-gif", "rune-png"}
    known_crates = set()
    for manifest in list((root / "crates").glob("*/Cargo.toml")) + list((root / "themes").glob("*/Cargo.toml")):
        try:
            m = re.search(r'^name\s*=\s*"([A-Za-z0-9_-]+)"', manifest.read_text(encoding="utf-8", errors="replace"), re.M)
        except OSError:
            m = None
        if m:
            known_crates.add(m.group(1))
    crate_re = re.compile(r"`(rune-[a-z0-9-]+)`")
    bad_crates = []
    if known_crates:
        for doc, lines in docs:
            for lineno, line in enumerate(lines, 1):
                for name in crate_re.findall(line):
                    if name in crate_allow or name in known_crates:
                        continue
                    bad_crates.append((name, f"{doc.relative_to(SKILL_DIR)}:{lineno}"))

    bad_examples = []
    have_examples = (root / "examples").is_dir()
    tracked_examples = git_tracked_examples(root) if have_examples else set()
    if have_examples:
        for name, loc in sorted(example_dirs):
            if not (root / "examples" / name).is_dir():
                bad_examples.append((f"examples/{name}", loc))
            elif tracked_examples and name not in tracked_examples:
                bad_examples.append((f"examples/{name} (not tracked by git; local-only)", loc))
    for name, loc in sorted(kit_examples):
        if not (root / "crates" / "rune-kit" / "examples" / name).is_file():
            bad_examples.append((f"crates/rune-kit/examples/{name}", loc))
    for name, loc in sorted(rune_examples):
        if not (root / "crates" / "rune" / "examples" / name).is_file():
            bad_examples.append((f"crates/rune/examples/{name}", loc))

    print(f"referenced: {len(used)}; missing: {len(missing)}; source-only: {len(source_only)}"
          + ("" if have_examples else " (examples/ not present in this snapshot; example paths skipped)"))
    for name, locs in source_only:
        print(f"WARN source-only {name} (not in api-index; fn found in source)  <- {', '.join(locs[:3])}")
    for name, locs in missing:
        print(f"MISSING {name}  <- {', '.join(locs[:3])}")
    for path, loc in bad_examples:
        print(f"BAD EXAMPLE PATH {path}  <- {loc}")
    for name, loc in token_missing:
        print(f"MISSING TOKEN {name}  <- {loc}")
    for name, loc in bad_crates:
        print(f"BAD CRATE {name}  <- {loc}")
    print(f"token paths: checked against source; missing: {len(token_missing)}")
    print(f"crate names: checked against workspace manifests; bad: {len(bad_crates)}")
    return 1 if (missing or bad_examples or token_missing or bad_crates) else 0

if __name__ == "__main__":
    raise SystemExit(main())
