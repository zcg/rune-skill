---
name: rune
description: "Use when building, debugging, testing, or reviewing an app with Rune (anomalyco/rune), the GPU-rendered Rust UI framework — not the Rune scripting language. Rune is pre-1.0 and changes fast (breaking changes common, no stable release); verify against current source and compiled examples. Keywords: rune, rune-kit, AppSpec, El, Cx, Tx, Runtime, headless, --snap, --tree, anomalyco/rune."
---

# Rune (thin official skill)

Rune is a pre-1.0, GPU-rendered Rust UI framework. `dev` moves fast (hundreds of commits/day),
**breaking changes and renames are normal**, and there is **no stable release** — pin a `dev` rev
or use a local path. Prose docs can lag the code. Treat sources in this order:

1. Rust source in `crates/**` (what compiles).
2. Compiled examples in `examples/**`, `crates/rune-kit/examples/**`, `crates/rune/examples/**`.
3. Generated indexes: `docs/api-index.md`, `docs/kit-api-index.md`.
4. Prose docs: `crates/rune/README.md`, `examples/README.md`, `REACT.md`, `WEB.md`,
   `crates/rune-kit/README.md`, `crates/rune-cli/README.md`, `AGENTS.md` — **orientation only;
   they can lag the code.** Never copy an API name or behavior claim from prose docs without
   confirming it in source or a compiled example. If a doc/index disagrees with source, source wins.

## Before writing code

- You are in (or have) a Rune checkout. Update it when asked:
  `git fetch origin dev && git merge --ff-only origin/dev` (never discard local changes; never
  rewrite `dev`).
- Never guess builder methods. Grep `docs/api-index.md` / `docs/kit-api-index.md`, then confirm in
  `crates/rune-el/src/**`, `crates/rune-host/src/**`, `crates/rune-kit-core/src/**` when unsure.
  If index and source disagree, source wins.
- Find the closest compiled example by listing `examples/` and reading each example's
  `src/main.rs` / `src/lib.rs` header (use `examples/README.md` only as a convenience map — it
  can be incomplete), or `crates/rune-kit/examples/*.rs`. Read its `src/` and tests, and adapt
  it. Run it headlessly to confirm:
  `cargo run -p <example> -- --snap target/x.png --scene <s>`, `cargo test -p <example>`.
- Before trusting an identifier from a doc snippet, confirm it with `rg "fn <name>" crates/`
  or the generated index; when a doc is stale, note it or fix it in a separate change per
  `AGENTS.md` (do not edit docs just to make the skill pass).

## Core model (details in `crates/rune/README.md`)

- One owned state `S`; pure `fn view(&S, &mut Cx<S>) -> El`; handlers mutate `&mut S` and get
  `&mut Tx`; `.key("...")` preserves identity across commits.
- Layout is Rune's own flex/grid/block engine, not browser CSS: every element defaults to
  `flex-shrink: 0`, text is single-line until `.wrap()`, borders take 0 pt unless
  `.border_layout()`, and a `.grow()` scroll inside an auto-height column collapses unless ancestors
  have a bounded height and `.min_h(0.0)`.
- Alignment: `.items_center()`/`.center_y()` = cross axis (horizontal in `col()`);
  `.justify_center()` = main axis; `.center()` = both; `.self_center()` = child cross axis;
  `.align`/`.align_y` only affect text nodes.
- Hover/press visuals use `.hover_fill()`, `.press_fill()`, `.hover_border()`, `.press_border()` —
  do not store hover booleans in `S`. `poll` returns `true` only when visible state changed.
- Use `TextEdit` in `S` + `text_input(&s.field, style).on_edit(|s| &mut s.field)` for inputs;
  `Latest<T>` + `AppSpec.setup`/`poll` for async; `virtual_rows` + `memo` for long lists;
  `Live<T>` + `El::live_*` + `Tx::live_only()` for 60–120 Hz values.
- Duplicate sibling keys are renamed (breaking focus/animation) — test with
  `App::strict_keys(true)` / `RUNE_STRICT_KEYS=1`; verify `memo` with
  `rt.verify_memos(MemoVerifyMode::STRICT)` / `RUNE_VERIFY_MEMO=1`.

## Verify headlessly before claiming done

Debug builds include headless flags (release: `features = ["tooling"]`):

```sh
cargo run -- --snap target/app.png --scene on     # then look at the PNG
cargo run -- --tree target/tree.json              # element/layout/a11y tree
cargo run -- --script script.json --frames 24 --every 3 --strip target/strip.png
cargo test                                        # Runtime tests, no display needed
```

`Runtime::new(state, view, size, Env { system_dark, scale })` + `rt.frame(dt)`, `rt.click(key)`,
`rt.key(..)`, `rt.accessibility_json()` drive tests headlessly. Prefer asserting on
`accessibility_json()` (role/name/key/states) plus `find`/`presented`.

## Where to look next

- Core model, key routing, agent tooling: `crates/rune/README.md`
- Examples index: `examples/README.md`; `rune-kit` examples: `crates/rune-kit/examples/*.rs`
- API indexes: `docs/api-index.md`, `docs/kit-api-index.md`
- Components: `crates/rune-kit/README.md`; React migration: `REACT.md`; Web: `WEB.md`
- CLI (`new/dev/check/pins/doctor/bundle/android`): `crates/rune-cli/README.md`
- Repo contribution rules: `AGENTS.md`; internals: `ARCHITECTURE.md`, `docs/memory.md`
