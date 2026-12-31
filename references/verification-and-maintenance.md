# Verification & maintenance (source is truth; docs may lag)

Rune moves very fast (hundreds of commits/day on `dev`), and its prose docs (`README.md`,
`crates/rune/README.md`, `crates/rune-kit/README.md`, `examples/README.md`, platform guides) can lag
the actual code. Treat sources in this order of trust:

1. **Actual Rust source** in `<RUNE_ROOT>/crates/**` (what compiles).
2. **Compiled examples** in `<RUNE_ROOT>/examples/**`, `<RUNE_ROOT>/crates/rune-kit/examples/**`,
   `<RUNE_ROOT>/crates/rune/examples/**` (built/tested in the workspace; see `examples-catalog.md`).
3. **Generated indexes** `<RUNE_ROOT>/docs/api-index.md`, `<RUNE_ROOT>/docs/kit-api-index.md`
   (generated from source by `scripts/gen-api-index.py`; usually in sync — verify with `--check`).
4. **Prose docs** (`README.md`, `crates/rune/README.md`, `REACT.md`, `WEB.md`, `examples/README.md`,
   `AGENTS.md`, ...) — useful context, but confirm API names and behavior against 1–3.

## Rules

- `<RUNE_ROOT>` is the user's checkout/mirror of upstream for syncing and reference. Do **not** edit
  repo files (docs, source, examples) to maintain the skill, and do not create scratch repos or
  crates for verification — only read/run what is already there. Keep the user's local uncommitted
  changes untouched.
- **Keep the official skill in sync.** `<RUNE_ROOT>/skills/rune/SKILL.md` is the official thin
  in-repo skill; this community skill absorbs it. When it changes upstream, fold new guidance into
  `SKILL.md` or the matching reference rather than keeping two divergent copies.
- **Never commit machine-specific paths.** Resolve `<RUNE_ROOT>` at run time (see below). If the user
  gives you a local checkout path, you may save it in `local-repo.txt` in this skill's directory
  (gitignored, one path per line) so future sessions reuse it without asking.
- Sync the checkout only when the user asks: `git -C <RUNE_ROOT> fetch origin dev` then
  `git -C <RUNE_ROOT> merge --ff-only origin/dev` (fast-forward only; never rewrite `dev`; ask first
  if there are local modifications).
- Updating the skill: edit only this skill's files (`SKILL.md`, `references/`, `scripts/`), then
  commit/push to the skill's GitHub repo (see `README.md`) and bump the "Last verified against"
  line in `SKILL.md`.

## Resolving `<RUNE_ROOT>`

`scripts/check-api-names.py --print-root` and `scripts/verify-skill.sh` resolve the root in order:

1. CLI argument (`verify-skill.sh /path/to/rune`);
2. `$RUNE_ROOT` environment variable;
3. `local-repo.txt` in the skill directory (gitignored; one path per line, `#` comments ok);
4. current directory or ancestors containing `crates/rune/Cargo.toml`;
5. Cargo's cached git checkout: `$CARGO_HOME/git/checkouts/rune-*/**` (or `~/.cargo/git/checkouts/...`);
6. Cargo registry source snapshot: `$CARGO_HOME/registry/src/*/rune-ui-*/` (crates.io dev snapshots;
   flattened layout, no `examples/` or `docs/api-index.md` — the checker falls back to source-only
   verification and skips index/example checks).

If nothing is found the scripts exit with instructions. The agent-facing protocol for getting
source (ask the user, shallow clone, cargo cache, network fallback) is in `SKILL.md`
"First: get the current Rune source". Never clone into or write to `<RUNE_ROOT>` on your own.

## Automated checks (run these first)

From this skill's directory:

```sh
bash scripts/verify-skill.sh              # resolves <RUNE_ROOT> automatically
# or: bash scripts/verify-skill.sh /path/to/rune
# or: RUNE_ROOT=/path/to/rune bash scripts/verify-skill.sh
```

It runs:

1. `python3 scripts/check-api-names.py` — scans every `El::x`, `Cx::x`, `Tx::x`, `App::x`,
   `AppSpec.x`, `AppSpec::x` name in `SKILL.md` + `references/*.md`:
   - **in `docs/api-index.md`** → ok;
   - **not in index but `fn name` found in source** → warning (stale index or macro-generated name;
     likely real — confirm signature in source);
   - **not found anywhere** → error; fix the skill.
   When the tree has `examples/`, it also checks referenced `examples/<name>` directories and
   `crates/rune-kit/examples/<file>.rs` / `crates/rune/examples/<file>.rs` files exist. In a git
   checkout each referenced `examples/<name>` must also be tracked by git — a local-only untracked
   example directory is reported as `BAD EXAMPLE PATH ... (not tracked by git; local-only)`.
   It also checks backticked `rune-*` crate names against the workspace's `crates/*/Cargo.toml` and
   `themes/*/Cargo.toml` package names (known non-crate aliases are allowlisted in the script), so
   renamed/extracted crates surface as errors instead of stale prose.
   It also checks module-qualified token paths in the skill docs — `tok::`, `motion::`, `radius::`,
   `type_::`, `space::`, `Spring::` — against the defining source (`rune-core/src/tok.rs`,
   `rune-motion/src/tokens.rs`, `rune-motion/src/spring.rs`); a made-up sibling (e.g. `BOUNCY`
   under `motion::` — it is `Spring::BOUNCY`) is an error.
   `python3 scripts/check-api-names.py --app <file.rs>` runs the same token-path check against an
   app source file without compiling — use it as a preflight before the first slow Rune build.
2. `python3 <RUNE_ROOT>/scripts/gen-api-index.py --repo <RUNE_ROOT> --check` (main index; full
   checkout only)
3. `python3 <RUNE_ROOT>/scripts/gen-api-index.py --repo <RUNE_ROOT> --kit --check` (kit index)

If `--check` fails, the committed index is stale relative to source. Do not edit the repo; generate
a current copy elsewhere for inspection, e.g.
`python3 <RUNE_ROOT>/scripts/gen-api-index.py --repo <RUNE_ROOT> --out /tmp/api-index.md`, and
rely on source grep + examples until upstream refreshes it.

## Manual source verification (when docs/index are uncertain)

- Method/field existence + signature:
  ```sh
  rg -n "fn <name>" "$RUNE_ROOT/crates/rune-el/src" "$RUNE_ROOT/crates/rune-host/src" \
     "$RUNE_ROOT/crates/rune-runtime/src" "$RUNE_ROOT/crates/rune/src" \
     "$RUNE_ROOT/crates/rune-kit-core/src" "$RUNE_ROOT/crates/rune-headless/src"
  ```
  then read the surrounding `impl` block.
- Public exports: read `crates/rune/src/lib.rs` (`pub use ...`), `crates/rune-kit/src/lib.rs`,
  `crates/rune-kit-core/src/lib.rs`, `crates/rune-kit-core/src/tokens/`.
- Struct literal fields: check the struct definition (e.g. `AppSpec` in
  `crates/rune-host/src/app/spec.rs`, `Env` in `crates/rune-el/src/runtime/cx.rs`).
- Behavior questions ("does Return submit or newline?", "which key wins?"): read the source module
  named in the index (`crates/rune-el/src/el/...`) and the closest compiled example.
- Kit components: `crates/rune-kit-core/src/**`, `docs/kit-api-index.md`, stories in
  `examples/kit-gallery/src/stories/**`, `crates/rune-kit/examples/*.rs`.
- Examples: read the `//!` header + `src/`, run headlessly from `<RUNE_ROOT>`
  (`cargo run -p <name> -- --snap target/x.png --scene <s>`, `cargo test -p <name>`), or inspect
  `scripts/*.json` / `tests/`.

## Refresh checklist after upstream moves

1. Note current state: `git -C <RUNE_ROOT> log -1 --format='%h %ci %s'`.
2. Run `scripts/verify-skill.sh`; fix any errors (source-confirmed names only).
3. Skim what changed since the skill's "Last verified against" commit:
   - `git -C <RUNE_ROOT> log <old>..HEAD --format='%h %ad %s' --date=short -- crates/rune-el crates/rune-host crates/rune-runtime crates/rune-render-core crates/rune-kit-core crates/rune/src/lib.rs docs examples skills`
   - `git -C <RUNE_ROOT> diff <old>..HEAD -- skills/` (official thin skill changes to absorb)
   - `git -C <RUNE_ROOT> diff --stat <old>..HEAD -- docs examples crates/rune/README.md crates/rune-kit/README.md`
   - `ls <RUNE_ROOT>/changelog/unreleased/` and read entries touching `El`, `Cx`, `Tx`, `App`,
     `AppSpec`, kit components, CLI, platforms.
   - New/renamed examples: compare `ls <RUNE_ROOT>/examples` / `ls <RUNE_ROOT>/crates/rune-kit/examples`
     with `references/examples-catalog.md`; update the catalog and quick map.
4. Check for renamed/removed APIs flagged by the checker or by `gen-api-index.py --check` failures;
   verify replacements in source, then update all skill files.
5. Update the "Last verified against" line in `SKILL.md` and the footer of `README.md` (commit short hash + date).
   Remember to check `docs/api-index.md` name additions (not only removals): extract added
   `El::/Cx::/Tx::/App::/AppSpec::` methods between the old rev and `HEAD` and fold the important
   ones into `core-api.md` / `liquid-glass.md` / `rune-kit.md`.
6. Keep `SKILL.md` under ~500 lines; push detail into `references/`; avoid duplicating long lists
   that already live in `examples-catalog.md` or the repo's generated indexes.
