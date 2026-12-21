# Proposal: a thin, *verified* official in-repo Rune agent skill

Follow-up to the two decisions raised on anomalyco/rune#11075.

## Important caveat: official prose docs can lag the code

"Thin and delegating" is only safe if the things it delegates to are trustworthy. Right now they
are not uniformly so (see #11072):

- **Generated indexes are safe at this moment** — `docs/api-index.md` and
  `docs/kit-api-index.md` are generated from source by `scripts/gen-api-index.py`, and
  `--check` / `--kit --check` pass at `1b5291f316`. They are only safe going forward if CI runs
  those checks on every change.
- **Compiled examples are safe** — `examples/**`, `crates/rune-kit/examples/**`,
  `crates/rune/examples/**` are built/tested by the workspace. Their *source* is truth; the
  hand-written index above them (`examples/README.md`) is not: it currently omits 6 tracked
  examples (`android-gallery`, `android-hello`, `ios-hello`, `kit-bench`, `perf-bench`,
  `shelf-bench`).
- **Prose docs are not safe as an API reference** — `crates/rune/README.md` still names
  nonexistent APIs (`App::on_key`, `App::single_instance`, `App::menu`, `App::tray`,
  `App::shortcuts`) and uses `AppSpec::field` instead of the `AppSpec.field` struct fields;
  `REACT.md`, `WEB.md`, `ELECTRON.md`, `ANDROID.md` repeat that notation; `crates/rune-cli/README.md`
  misses several built-in commands (`preview`, `capture`, `replay`, `inspect`, `split`, `version`,
  `help`); `crates/rune/Cargo.toml` / `src/lib.rs` still say "Taffy layout".

So a thin skill that says "go read `crates/rune/README.md` / `examples/README.md`" can send agents
to stale APIs unless we (a) make the skill explicitly **source-first** and (b) add CI guards so
the delegated artifacts cannot silently drift.

## Revised design: thin + verified

### 1. Skill contract is source-first, not doc-first

Even the thin in-repo `skills/rune/SKILL.md` must state the trust order:

1. Rust source in `crates/**` (what compiles).
2. Compiled examples in `examples/**`, `crates/rune-kit/examples/**`, `crates/rune/examples/**`.
3. Generated indexes `docs/api-index.md`, `docs/kit-api-index.md`.
4. Prose docs (`crates/rune/README.md`, `examples/README.md`, `REACT.md`, `WEB.md`,
   `crates/rune-kit/README.md`, `crates/rune-cli/README.md`) — **orientation only; may lag; never
   quote an API name or behavior claim from prose docs without confirming it in source/examples.**

It should also say: if an index/doc disagrees with source, source wins; list `examples/`
directories directly instead of trusting only `examples/README.md`.

### 2. Only delegate to artifacts protected by CI

- **Generated indexes:** run `python3 scripts/gen-api-index.py --check` and
  `--kit --check` in CI; failure blocks.
- **Examples index:** add a check that every `examples/<dir>` (and `crates/rune-kit/examples/*.rs`)
  appears in `examples/README.md` and vice versa — or generate the examples index from each
  example's `Cargo.toml` + `//!` header. Fix the 6 missing entries from #11072.
- **Prose docs + skill:** add `scripts/check-agent-skill.py` (or `scripts/check-docs.py`) that
  scans backticked `El::`, `Cx::`, `Tx::`, `App::`, `AppSpec::` identifiers and `AppSpec.<field>`
  in `skills/**/*.md` **and** hand-written `*.md` docs against `docs/api-index.md` / source `fn`
  definitions; verifies relative links resolve and referenced example paths exist. The logic is
  already implemented (MIT) in
  https://github.com/zcg/rune-skill/blob/main/scripts/check-api-names.py and can be adapted.
  Run it in `scripts/check-local.sh` and CI.
- **CLI README:** check its command list against `rune --list` or document that `rune --list`
  is canonical.

With those guards, the thin skill only holds rarely-changing guidance (pre-1.0 volatility,
source-first order, headless loop, top pitfalls) and CI proves every identifier/link still exists.

### 3. Optional self-verification at runtime

The skill can tell agents: "Before trusting a doc snippet or an identifier you are unsure about,
run `python3 scripts/check-agent-skill.py` / grep the source." This keeps it safe even if a doc
edit lands without the CI check running.

### 4. Phasing

1. **Prerequisite:** fix #11072 (hand-written docs, CLI README, examples index) and land the CI
   guards above so the delegated docs are trustworthy.
2. **Then** add the thin `skills/rune/SKILL.md` (source-first wording + links to the guarded
   artifacts). Draft:
   https://github.com/zcg/rune-skill/blob/main/proposal/thin-SKILL.md
3. **Optional:** add the one-line community link in `README.md` or `docs/community.md`.

If maintainers prefer not to take on the docs/CI guards right now, the safer option is to **not**
ship a thin doc-delegating skill yet — the community skill (`zcg/rune-skill`) already implements
source-first verification, source discovery for out-of-repo projects (local checkout, Cargo cache,
shallow clone, `gh`/`curl` fallback), an examples catalog, `rune-kit`/recipes/headless references,
and `scripts/verify-skill.sh`; it is MIT and community-maintained, so it can serve as the
interim/external experience without adding a maintained surface inside the repo.

## Decision 1 — in-repo skill: yes, but thin + verified

Proposed layout:

```text
skills/rune/SKILL.md                 # thin, hand-written guidance (~100-150 lines)
scripts/check-agent-skill.py         # drift guard for skill + hand-written docs
```

No `skills/rune/references/` copy: link to repo files directly (`../../docs/api-index.md`,
`../../examples/README.md`, ...). The community repo (`zcg/rune-skill`) stays the deep companion
(examples catalog, rune-kit component guide, recipes, headless testing, platform/CLI details).

## Decision 2 — README link to community skills: one clearly-labeled line

Preferred: add **one** short line under `README.md` "Use it with your agent" (or in a small
`docs/community.md` if the README should stay strictly in-repo), clearly marked unofficial and
community-maintained, e.g.:

> Community agent skill (unofficial, MIT): [`zcg/rune-skill`](https://github.com/zcg/rune-skill) —
> source-first workflow, examples catalog, `rune-kit` and headless-testing references. The in-repo
> skill, docs and examples remain canonical.

The community repo is maintained outside the Rune repo, so it adds no maintenance burden; if it
falls behind, removing one line is enough. If maintainers prefer no external links in `README.md`,
put the same line in `docs/community.md` (or a pinned Discussion) and link it from the docs list.

## Summary of the split

| Surface | Owner | Content |
| --- | --- | --- |
| `skills/rune/SKILL.md` (in-repo) | Rune maintainers | Thin, canonical workflow + links; CI-checked, source-first wording |
| `docs/api-index.md`, `docs/kit-api-index.md` | generated | Exact public API names (CI `--check`) |
| `examples/README.md`, `examples/*`, `crates/rune-kit/examples/*` | Rune repo | Compiled behavior references (examples index CI-checked/generated) |
| hand-written docs (`crates/rune/README.md`, `REACT.md`, ...) | Rune maintainers | Orientation only; checked by doc identifier guard (#11072) |
| `zcg/rune-skill` (community) | community | Deep companion: examples catalog, rune-kit usage, recipes, headless testing, platform/CLI, source discovery for external projects |
