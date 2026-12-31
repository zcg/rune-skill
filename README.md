# rune-skill

> Community, unofficial **AI agent skill** for building with [Rune](https://github.com/anomalyco/rune) —
> the GPU-rendered Rust UI framework (not the Rune scripting language).

This skill teaches coding agents how to build, debug, and test Rune apps reliably while Rune is
**pre-1.0 and moving extremely fast**: hundreds of commits per day on `dev`, frequent breaking
changes and renames, and no stable release. Instead of trusting memorized APIs or prose docs that
can lag the code, the skill directs the agent to **read the current source and compiled examples**,
verify every API name against them, and check its work headlessly.

## What it covers

- **Source-first verification** — how to locate/update Rune source (local checkout → Cargo git
  checkout/registry cache → ask the user → shallow clone → `gh`/`curl`/web fallback), how to verify
  API names against Rust source, and how to refresh this skill after upstream moves.
- **Compiled examples catalog** — every example in `examples/`, `crates/rune-kit/examples/`, and
  `crates/rune/examples/` mapped to what it teaches, its key APIs, and its headless command.
- **Core API & layout** — `AppSpec`/`App`, `El`, `Cx`, `Tx`, state patterns, layout/alignment traps,
  theming, keyboard routing, accessibility.
- **`rune-kit`** — `Kit` tokens, buttons/inputs/selects, dialogs/menus/toasts, table/tree/markdown/
  diff/shell components, plus newer `NodeGraph`, `Timeline`, `Sortable`, `MediaViewer`, `ZoomPan`,
  `WheelPicker`, `Sheet`/`Drawer`, `SwipeRow`, `NumberPad`, with verified usage patterns.
- **Lean builds & feature trimming** — `references/lean-builds-and-features.md`: `default-features =
  false` recipes, `full-runtime` vs `flat-core`, per-feature stub behaviour, `rune-kit` feature
  selection, release-lean profile, and runtime GPU/memory knobs.
- **Liquid Glass & materials** — dedicated design + implementation guide (`references/liquid-glass.md`):
  Apple-aligned rules (chrome-only, restraint, legibility, concentric corners, lighting, material
  motion, accessibility) mapped onto Rune's three tiers: `El::system_material` (OS material),
  `El::backdrop_blur(BackdropBlur)` (cross-platform frost), and `rune_fx::Fx::lens` (refractive
  optics in a `Compositor` effect slot), with parameter recipes, performance switches and a review checklist.
- **Headless testing** — `--snap`, `--tree`, `--script`, `--strip`, `--video`, `--trace`, scenes,
  `Runtime` tests, accessibility assertions.
- **Recipes** — copy-paste patterns for common app tasks (keyed lists, controlled inputs, `Latest` +
  `poll`, modals, virtual lists, live values, shortcuts, theme switching, OS integration, tests).
- **Platforms & CLI** — `rune new/dev/check/pins/doctor/bundle/android`, web/Android/iOS builds,
  hot reload, desktop integration.
- **Internals & maintenance** — crate layering, frame pipeline, repo rules, and a refresh checklist
  with automated checks (`scripts/verify-skill.sh`, `scripts/check-api-names.py`).

## Install

Agent skills are directories containing `SKILL.md` plus optional `references/` and `scripts/`.
Clone this repo wherever your agent discovers skills, for example:

```sh
# Generic / ~/.agents layout
git clone https://github.com/zcg/rune-skill ~/.agents/skills/rune

# Claude Code layout
git clone https://github.com/zcg/rune-skill ~/.claude/skills/rune
```

Or copy the folder into your agent's skills directory. The skill has no runtime dependencies;
Python 3 is only needed for the optional verification scripts.

## First run: Rune source

Rune changes too fast for any static reference to be sufficient, so on first use the skill tells
the agent to find the **current** Rune source:

1. Check `$RUNE_ROOT`, `local-repo.txt` in the skill directory, the current workspace, Cargo's
   cached git checkout (`$CARGO_HOME/git/checkouts/rune-*`), and Cargo registry snapshots
   (`$CARGO_HOME/registry/src/*/rune-ui-*`).
2. If none is found, ask the user: (a) provide an existing local checkout path, (b) allow a shallow
   clone (`git clone --depth 1 --branch dev https://github.com/anomalyco/rune <dir>`), (c) use the
   Cargo cache read-only, or (d) fall back to GitHub over the network (`gh`, `curl`, web).
3. If the user provides a local path, the agent may save it in `local-repo.txt` (gitignored) so
   later sessions reuse it without asking. The checkout is updated with
   `git fetch origin dev && git merge --ff-only origin/dev` only when the user agrees (never
   discarding local changes).

## Verify this skill against your Rune checkout

```sh
bash scripts/verify-skill.sh                 # resolves Rune source automatically
bash scripts/verify-skill.sh /path/to/rune   # or pass it explicitly
RUNE_ROOT=/path/to/rune bash scripts/verify-skill.sh
```

The script checks:

- every `El::`, `Cx::`, `Tx::`, `App::`, `AppSpec::` name in `SKILL.md` / `references/*.md` against
  `docs/api-index.md` and, when missing there, against `fn` definitions in the Rust source;
- that referenced `examples/<name>` directories and `crates/rune-kit/examples/*.rs` files exist
  (when the tree includes `examples/`) and, in a git checkout, that each referenced example is
  **tracked by git** (so a local-only example cannot leak into the skill);
- that backticked `rune-*` crate names exist in the workspace manifests (`crates/*`, `themes/*`);
- that `docs/api-index.md` and `docs/kit-api-index.md` are in sync with the source
  (`scripts/gen-api-index.py --check`, full checkouts only).

`scripts/check-api-names.py --print-root` prints the resolved source root. It searches, in order:
CLI argument, `$RUNE_ROOT`, `local-repo.txt`, current dir/ancestors, Cargo git checkouts, Cargo
registry snapshots.

## Repository layout

```text
SKILL.md                              main skill instructions
references/
  quickstart-and-project-setup.md     dependency pinning, mirrors/offline, feature flags, prerequisites
  core-api.md                         El / Cx / Tx / App / AppSpec, state patterns, key routing, a11y
  layout-and-styling.md               layout rules, alignment traps, theming
  rune-kit.md                         rune-kit components and conventions
  recipes.md                          copy-paste recipes for common app tasks
  liquid-glass.md                     Liquid Glass design rules + three implementation tiers + checklist
  lean-builds-and-features.md         feature trimming, default-features recipes, memory/build budgets
  examples-catalog.md                 map of every compiled example to what it teaches
  headless-and-testing.md             headless CLI, input scripts, Runtime tests, visual checks
  platforms-cli.md                    rune CLI, web/Android/iOS, hot reload, desktop, packaging
  architecture-and-contributing.md    crate map, frame pipeline, repo rules, recent direction
  verification-and-maintenance.md     source-first verification and refresh checklist
scripts/
  check-api-names.py                  API-name and example-path checker (source-aware)
  verify-skill.sh                     runs all checks
proposal/
  official-skill.md                   design proposal for a thin official in-repo skill (issue #11075)
  thin-SKILL.md                       draft of that thin official skill
```

## Staying up to date

Rune is a moving target. To refresh this skill:

1. `git -C <rune-checkout> fetch origin dev && git -C <rune-checkout> merge --ff-only origin/dev`
2. `bash scripts/verify-skill.sh` (API names, token paths, crate names, example paths, indexes)
3. Skim recent changes (`git log <last-verified>..HEAD -- crates/rune-el crates/rune-host crates/rune-runtime docs examples skills`,
   `changelog/unreleased/`, new/renamed examples, newly added `docs/api-index.md` methods) and
   update the affected references. Diff `<RUNE_ROOT>/skills/rune/SKILL.md` (official thin skill) and
   absorb anything new.
4. Bump the "Last verified against" commit in `SKILL.md` and below.
5. `git pull` in this repo (or open a PR) to share the update.

Last verified against Rune `dev` @ `59ff82f1ed` (2026-12-31), including the official thin in-repo
skill (`skills/rune/SKILL.md`) and the crate-extraction wave.

## License & disclaimer

MIT — see [LICENSE](LICENSE). This is a community project, **not affiliated with or endorsed by
Anomaly / anomalyco**. Rune itself is MIT-licensed; see its repository for details.
