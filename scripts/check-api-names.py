#!/usr/bin/env python3
"""Verify API names and example paths used in the rune skill against a rune source tree.

Usage:
    python3 check-api-names.py [RUNE_ROOT]
    python3 check-api-names.py --print-root [RUNE_ROOT]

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
checked for existence when the examples directories are present.
"""
import os
import re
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

def main() -> int:
    args = [a for a in sys.argv[1:]]
    print_root = "--print-root" in args
    args = [a for a in args if a != "--print-root"]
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
    for doc, lines in load_docs():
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

    bad_examples = []
    have_examples = (root / "examples").is_dir()
    if have_examples:
        for name, loc in sorted(example_dirs):
            if not (root / "examples" / name).is_dir():
                bad_examples.append((f"examples/{name}", loc))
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
    return 1 if (missing or bad_examples) else 0

if __name__ == "__main__":
    raise SystemExit(main())
