# Proposal: a thin official in-repo Rune agent skill

Answers to the two decisions raised on anomalyco/rune#11075.

## Decision 1 — in-repo skill: yes, but thin and index-delegating

Ship `skills/rune/SKILL.md` (~100–150 lines) as the **only** hand-maintained skill surface in the
repo. It must not duplicate API lists, component docs, recipes, or the examples catalog. Instead it
points at the existing canonical surfaces:

- `docs/api-index.md`, `docs/kit-api-index.md` — generated method/type indexes
- `examples/README.md` + `examples/hello` — compiled examples
- `crates/rune/README.md` — core model, layout traps, agent tooling, key routing
- `crates/rune-kit/README.md`, `crates/rune-cli/README.md`, `REACT.md`, `WEB.md`
- `AGENTS.md` — repo contribution rules

Why this is cheap to maintain: the skill body contains only guidance that changes rarely
(pre-1.0 volatility, source-first verification order, headless verification loop, top pitfalls) and
links to generated/compiled sources of truth. When public APIs change, `gen-api-index.py` already
updates the indexes; the skill only needs a CI check to prove its identifiers and links still exist.

Proposed layout:

```text
skills/rune/SKILL.md                 # thin, hand-written guidance (~100-150 lines)
scripts/check-agent-skill.py         # drift guard (see below)
```

No `skills/rune/references/` copy: link to repo files directly (`../../docs/api-index.md`,
`../../examples/README.md`, ...). The community repo (`zcg/rune-skill`) stays the deep companion
(examples catalog, rune-kit component guide, recipes, headless testing, platform/CLI details).

### Drift guard (CI)

Add a small check that fails when the skill drifts from source, reusing the approach from
`zcg/rune-skill/scripts/check-api-names.py` (MIT):

1. Every backticked `El::`, `Cx::`, `Tx::`, `App::`, `AppSpec::` identifier in `skills/**/*.md`
   must exist in `docs/api-index.md` (or as `fn <name>` in `crates/**` when the index lags).
2. Every relative link in `skills/**/*.md` must resolve to an existing repo file.
3. Every `examples/<name>` / `crates/rune-kit/examples/<file>.rs` reference must exist.
4. Existing `gen-api-index.py --check` and `--kit --check` already cover the indexes themselves.

Run it from `scripts/check-local.sh` and the relevant CI job, next to `gen-api-index.py --check`.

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
| `skills/rune/SKILL.md` (in-repo) | Rune maintainers | Thin, canonical workflow + links; CI-checked |
| `docs/api-index.md`, `docs/kit-api-index.md` | generated | Exact public API names |
| `examples/README.md`, `examples/*`, `crates/rune-kit/examples/*` | Rune repo | Compiled behavior references |
| `zcg/rune-skill` (community) | community | Deep companion: examples catalog, rune-kit usage, recipes, headless testing, platform/CLI, source discovery for external projects |
