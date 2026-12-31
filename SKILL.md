---
name: rune
description: "Use when building, debugging, testing, reviewing, or designing a UI app with Rune (anomalyco/rune — the GPU-rendered Rust UI framework, not the Rune scripting language). Covers `rune`, `rune-kit`, `AppSpec`/`App`, `El`/`Cx`/`Tx`, layout, motion, Liquid Glass materials and GPU effects, headless verification (`--snap`, `--tree`, `--script`, `Runtime` tests), `rune` CLI, web/Android/iOS, and working inside the Rune repo itself. Rune is pre-1.0 and changes fast: this skill verifies against current source and compiled examples. Keywords: rune, rune-ui, rune-kit, rune_kit, rune_theme_opencode, AppSpec, El, Cx, Tx, Runtime, headless, snapshot, examples, liquid glass, system material, backdrop blur, lens, anomalyco/rune."
---

# Rune — Rust GPU-rendered UI framework (anomalyco/rune)

> Community agent skill for building with **Rune** (`github.com/anomalyco/rune`), merged with the
> official thin in-repo skill (`<RUNE_ROOT>/skills/rune/SKILL.md`). Rune is **not** the Rune
> scripting language (`rune-rs`).
>
> **Rune is pre-1.0 and moves extremely fast.** Expect breaking changes, renames, removals and
> crate extractions, and **no stable release** (do not assume crates.io semver; pin a `dev` rev or
> use a local path). Prose docs — and even generated indexes — can lag source. **Never trust
> memorized APIs: verify the current source and compiled examples, then check your work headlessly.**
>
> **Last verified against:** `dev` @ `59ff82f1ed` (2026-12-31). This skill is a map, not the
> territory. See `references/verification-and-maintenance.md`; re-run `scripts/verify-skill.sh`
> after upstream moves.

Rune renders native UI on macOS, Windows, Linux, iOS, Android and wasm32 web with its own renderer,
text stack, layout engine (Flexbox/Grid/Block), analytic springs, accessibility bridges, and
**headless agent tooling**: every app can render to PNG, dump an element/accessibility tree, and be
driven with scripted input on a deterministic virtual clock.

## Source-first trust order

`dev` moves quickly and prose docs can lag the code. Always verify API names, signatures, and
behavior in this order:

1. **Rust source** (`<RUNE_ROOT>/crates/**`) — authoritative when anything disagrees.
2. **Compiled examples** (`<RUNE_ROOT>/examples/*`, `crates/rune-kit/examples/*.rs`,
   `crates/rune/examples/*.rs`) — list the directories directly so newly added examples are not missed.
3. **Generated API indexes** — `docs/api-index.md` (`El`, `Cx`, `Tx`, `App`, `AppSpec`) and
   `docs/kit-api-index.md` (`rune-kit`). Grep first (`rg "<name>" <RUNE_ROOT>/docs/api-index.md`),
   then open the referenced source line. If index and source disagree, **source wins**; an out-of-sync
   index is reported by `scripts/verify-skill.sh` (`gen-api-index.py --check`).
4. **Prose docs** — orientation only: `crates/rune/README.md`, `examples/README.md`, `REACT.md`,
   `WEB.md`, `ANDROID.md`, `IOS.md`, `ELECTRON.md`, `ARCHITECTURE.md`, `AGENTS.md`, `docs/memory.md`,
   `docs/rust-best-practices.md`.

## First: get the current Rune source (local first, network last)

Because Rune changes constantly, read the **current** source and examples before writing code.
Resolve `<RUNE_ROOT>` in this order:

1. **Reuse local source if present:**
   - `$RUNE_ROOT` environment variable;
   - `local-repo.txt` in this skill's directory (one path per line; gitignored);
   - current directory or ancestors containing `crates/rune/Cargo.toml`;
   - Cargo's cached git checkout: `$CARGO_HOME/git/checkouts/rune-*/**`;
   - Cargo registry source snapshot: `$CARGO_HOME/registry/src/*/rune-ui-*/` (flattened, no
     `examples/` or indexes — the checker falls back to source-only verification).
   If it is a git clone of `anomalyco/rune`, update it to latest `dev` only when the user asks
   (ask first if the working tree has uncommitted changes; never discard them):
   `git -C <RUNE_ROOT> fetch origin dev && git -C <RUNE_ROOT> merge --ff-only origin/dev`.
2. **If no local source is found, ask the user** (one short question): (a) path to an existing
   checkout (save it to `local-repo.txt`); (b) permission to shallow-clone
   `git clone --depth 1 --branch dev https://github.com/anomalyco/rune <dir>`; (c) use a Cargo
   cache read-only; (d) network fallback (`gh repo clone` / `gh api repos/anomalyco/rune/contents/...`
   / `curl raw.githubusercontent.com/anomalyco/rune/dev/<path>`). Do not clone or write outside the
   workspace without permission.
3. Throughout this skill, repo-relative paths (`crates/...`, `examples/...`, `docs/...`) live under
   `<RUNE_ROOT>`. **Never edit `<RUNE_ROOT>` to maintain this skill** — it mirrors upstream. Keep
   machine-specific paths only in `local-repo.txt`.

## Workflow

1. **Start from the closest compiled example:** `<RUNE_ROOT>/examples/hello` (minimal app),
   `examples/kit-gallery` (components), `examples/lab` + `examples/showreel` (materials/effects).
   Browse `examples/README.md` and the directories directly. Full catalog:
   `references/examples-catalog.md`.
2. **Look up APIs before guessing:** search `docs/api-index.md` / `docs/kit-api-index.md`, then read
   the referenced definition. Check the **namespace**, not just the identifier: `motion::SNAPPY`
   (token module) vs `Spring::BOUNCY` (associated const) are different namespaces; token modules are
   closed lists. Preflight your own app code before the slow cold build:
   `python3 <skill>/scripts/check-api-names.py --app src/main.rs`.
3. **Keep pins aligned:** every Rune dependency (and patch line) in a workspace must share the exact
   same git URL and `rev`; `dev` is fast-forward-only and never rewritten. Rune ships zero vendored
   crates and needs no `[patch.crates-io]` entries of its own. Use `rune check`, `rune pins sync`,
   `rune pins check`, or `scripts/check_rune_pins.py` for CI.
4. **Verify headlessly before claiming done:** `cargo test` for behavior plus `--snap`/`--tree` for
   rendering. **Look at the PNG yourself** (attach/read it) — a passing build does not mean the
   layout is right. Check light/dark and reduced-motion/transparency variants when relevant.

## Quickstart: a new Rune app

```sh
# from a local checkout (no install needed):
cargo run --manifest-path <RUNE_ROOT>/crates/rune-cli/Cargo.toml -- new my-app --path <RUNE_ROOT>
# or install once:
cargo install --git https://github.com/anomalyco/rune --rev <dev-rev> rune-cli
rune new my-app && cd my-app && rune dev
```

`rune new` generates: `Cargo.toml` (pinned `rune`, `[features] hot = ["rune/hot"]`,
`[profile.rune-hot]`), `rune.toml`, `src/main.rs` (state + `AppSpec` + a headless spring test),
`src/view.rs` (live-patchable under `rune dev`).

Manual dependency:

```toml
[package]
name = "my-app"
version = "0.1.0"
edition = "2024"

[features]
hot = ["rune/hot"]

[dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<40-char dev sha>" }
# During local iteration against the checkout:
# rune = { path = "<RUNE_ROOT>/crates/rune" }
# Components / theme (same URL + rev):
# rune-kit = { git = "https://github.com/anomalyco/rune", rev = "<sha>" }
# rune-theme-opencode = { git = "https://github.com/anomalyco/rune", rev = "<sha>" }
```

Minimal app:

```rust
use rune::tok::{self, motion, type_};
use rune::{AppSpec, Cx, El, col, el, text};

#[derive(Default)]
struct State { on: bool }

fn view(s: &State, cx: &mut Cx<State>) -> El {
    let dark = cx.system_dark();
    let t = tok::theme(dark);
    let knob = el()
        .key("knob").size(18.0, 18.0).radius(9.0).fill(t.knob)
        .absolute(if s.on { 18.0 } else { 2.0 }, 2.0);
    let switch = el()
        .key("switch").role("switch").label("Lights").checked(s.on)
        .focusable(true).size(38.0, 22.0).radius(11.0)
        .fill(if s.on { tok::accent(0, dark) } else { t.control_off })
        .motion(motion::SNAPPY)
        .on_press(|s: &mut State| s.on = !s.on)
        .child(knob);
    col().w_full().h_full().center().gap(16.0).fill(t.bg)
        .child(text(if s.on { "Lights on" } else { "Lights off" }).font(type_::TITLE).color(t.text))
        .child(switch)
}

fn main() {
    rune::run(AppSpec::<State> {
        scenes: &[("on", |s| s.on = true)],
        ..AppSpec::new("Lights", (320.0, 200.0), State::default, view)
    });
}
```

Verify headlessly (debug builds include the headless CLI automatically; release builds need
`features = ["tooling"]`):

```sh
python3 <skill>/scripts/check-api-names.py --app src/main.rs   # preflight tokens before building
cargo run -- --snap target/app.png --scene on                  # render a PNG, then LOOK at it
cargo run -- --tree target/tree.json                           # element/layout/a11y tree
cargo run -- --script script.json --frames 24 --every 3 --strip target/strip.png
cargo test                                                     # headless Runtime tests, no display needed
```

## Start from the closest example

| Need | Copy from |
| --- | --- |
| Minimal app / switch / spring / headless test | `examples/hello/src/main.rs` |
| Keyed list, add/remove, transitions, progress | `examples/todo/src/main.rs` |
| Controlled inputs, async `Latest`+`poll`, modal, a11y, tests | `examples/react-port/src/lib.rs` + `tests/port.rs` |
| Settings, theme/accent pickers, native menus, scenes | `examples/settings/src/main.rs` |
| `rune-kit` components and stories | `examples/kit-gallery/src/stories/**`, `crates/rune-kit/examples/*.rs` |
| App shell (sidebar/split/toolbar), table, tree, diff, editor | `crates/rune-kit/examples/{shell,table,tree,diff,rich_editor}.rs` |
| Liquid Glass: system materials, frosted bars, refracting lens | `examples/glass-card`, `examples/frosted-bar`, `examples/lab` (Lens), `examples/showreel` (`scenes/tabs.rs`) |
| Custom GPU effects / compositor (`rune-fx`, `rune-light`) | `examples/lab`, `examples/showreel`, `examples/cursed-settings`, `examples/gpu-compute` |
| Lottie animation playback (no upstream example) | `crates/rune-el/src/el/visuals/lottie.rs` (`lottie(..)`, `lottie_static`), `crates/rune-vector/src/lottie/control.rs` (`LottieControl`), `crates/rune/src/runtime/hooks_tests.rs` |
| 60-120 Hz live values without commits | `examples/live-values/src/main.rs` |
| Windows, tray, menus, dialogs, notifications | `examples/electron-port/src/{main,desktop}.rs`, `examples/launcher` |
| Drag/drop/clipboard, canvas/shapes, web, overlays | `examples/{drop-files,drag-out,rich-clipboard,shapes,sketch,web-hello,overlay}` |
| Mobile entry points | `examples/{ios-hello,android-hello,android-gallery}` |

More (all examples, `rune-kit` examples, low-level probes, exact headless commands):
`references/examples-catalog.md`.

## Core mental model

| Concept | Rune |
| --- | --- |
| State | One owned struct `S` (no hooks, no local component state) |
| View | Pure `fn(&S, &mut Cx<S>) -> El`; rebuilds on commit only |
| Events | `.on_press(\|s: &mut S\| ..)` / `\|s, tx: &mut Tx\| ..`; mutate `&mut S` directly |
| Identity | `.key("...")` on siblings; focus/scroll/text-field/spring state attaches to keys |
| Async work | `rune::Latest<T>` + `AppSpec.setup`/`AppSpec.poll`; `rune::task::spawn`/`serve`; `AppHandle::update_if` |
| Lists | keyed rows, `El::virtual_rows(count, est_h, key_fn, build_fn)`; `rune::memo(id, version, \|\| El)` |
| Derived state | `Tracked<T>` + `region("name", \|\| El)`, `Selector<T>`, `rune::memo` |
| High-frequency values | `Live<f32>` + `El::live_opacity/live_offset/live_scale/live_text` + `Tx::live_only()` |
| Text input | `TextEdit` field in `S`, `text_input(&s.field, style).on_edit(\|s\| &mut s.field)` |
| Styling | Builder methods: `.fill()`, `.radius()`, `.border()`, `.padding()`, `.gap()`, `.hover_fill()`, `.press_fill()` |
| Materials & effects | OS material `El::system_material(..)`; in-window frost `El::backdrop_blur(..)`; refractive lens `rune_fx::Fx::lens(..)` in an `El::effect(..)` slot via `Compositor`; see `references/liquid-glass.md` |
| Vector / Lottie | `canvas(..)`, `Shape`, `Path::from_svg`; `lottie(&control)`, `LottieCache`/`LottieControl` (`crates/rune-el/src/el/visuals/lottie.rs`, `crates/rune-vector/src/lottie/control.rs`) |
| Theme | `tok::theme(dark)`, `tok::accent(i, dark)`, `type_::{TITLE,BODY,LABEL}`, `radius::*`, `motion::*` |
| Components | `rune-kit` (`Button`, `Switch`, `Select`, `TextInput`, `Dialog`, `Menu`, `Tree`, `Table`, `DiffView`; `Markdown` behind feature `markdown`; `NodeGraph`/`Timeline`/`Table`/`MediaViewer` behind their named features — trim with `default-features = false`, see `references/lean-builds-and-features.md`) |
| Headless tests | `Runtime::new(state, view, size, env)`, `rt.frame(dt)`, `rt.click("key")`, `rt.key(..)`, `rt.accessibility_json()` |

## Top pitfalls (memorize these — they fail silently)

1. **Layout is not browser CSS.** Every element defaults to `display: flex`, `position: relative`,
   **`flex-shrink: 0`**, `box-sizing: border-box`. Children overflow narrow rows unless you opt in
   with `.shrink()`, `.grow(..)`, or `.truncate*()`.
2. **Text is single-line until `.wrap()`**; borders consume **0 pt** of layout unless
   `.border_layout()`.
3. **Scrolling inside flex columns:** `.grow(1.0)` sets `flex: 1 1 0`; a grown `.scroll(..)` in an
   auto-height column collapses to `0 pt`. Bound an ancestor height (`.h(..)` / `.h_full()`) and
   put `.min_h(0.0)` on every intermediate flex column above the scroll viewport.
4. **Alignment axes:** `.items_center()` / `.center_y()` = cross axis (`align-items`); in a `col()`
   they center **horizontally**. `.justify_center()` = main axis. `.center()` = both.
   `.self_center()` = this child on the cross axis. `.align`/`.align_y` only affect text inside
   text nodes, not containers. Alignment does not propagate through wrappers that grow taller.
5. **Content-hugging items need a cap:** `.self_start()` / `.w_fit()` chips inside a column do not
   clamp to the parent — add `.max_w_full()` / `.max_h_full()`.
6. **Duplicate sibling keys are renamed, not rejected** (`key#dupN` + warning), silently breaking
   focus/animations. Use `App::strict_keys(true)` / `rt.strict_keys(true)` / `RUNE_STRICT_KEYS=1`
   in tests. Scope repeated keys (`"modal/save"`, `"item-42"`); bare keys match window-wide.
7. **`memo` has no dependency lint.** Missing an input in `rune::memo(id, version, || ..)` gives a
   silently stale subtree. Run tests with `rt.verify_memos(MemoVerifyMode::STRICT)` or
   `RUNE_VERIFY_MEMO=1`. Row closures inside `memo` must capture stable IDs, not indices.
8. **Don't put hover state in `S`.** `.on_hover_change` mutating a bool commits the view on every
   hover. Use `.hover(..)`, `.hover_fill(..)`, `.hover_border(..)`, `.press_fill(..)`,
   `.hover_group()` — they paint without rebuilding `view`.
9. **`poll` must return `true` only when visible state changed.** Always returning `true` keeps the
   window awake. Fence async replies with `Latest<T>`, `rune::machine::Attempt`, or request IDs in
   `AppHandle::update_if`.
10. **Omitting an element unmounts its retained state** (scroll, focus, field state). For CSS
    `display: none` semantics that keep state, use `El::hidden(true)`.
11. **Focused buttons press on Space, not Return** (AppKit convention). Return goes to
    `.default_button()`. Web-ported buttons that should activate on Return need
    `.press_on_return()`. While a `TextEdit` is focused, `.on_key` is skipped — use
    `.on_key_preview(..)` or `App::on_key_capture` for shortcuts that must win while typing.
12. **Don't read `cx.window_layout(key)` in `view` for scroll-dependent checks** — it re-runs
    `view` on every scroll frame. Use `cx.window_layout_with(key, |r| ..)` (coarse predicate) or
    `cx.layout_size(key)` when only dimensions matter.
13. **Web has no system font discovery.** Glyphs like `⌘`, `✕`, `▸`, `↻` render as tofu unless
    bundled in `AppSpec.fonts`; draw icons as vector `Shape`s or bundled SVG icons.
14. **Token modules are closed lists; associated consts live on the type.** `motion::SNAPPY` exists,
    but `BOUNCY` is not a `motion::` token — it is `Spring::BOUNCY` (`Spring::new(secs, bounce)`).
    `type_::{BODY, LABEL, SECTION, TITLE, MONO_CAPTION}`, `radius::{SM, MD, LG}`,
    `space::{S1, S2, S3, S6}`; `motion::{INSTANT, SNAP, SETTLE, REFLOW, GLIDE, MORPH, POP, DRIFT,
    CAMERA, LEAD}` (+ `*_EXIT` pairs and aliases `SNAPPY, QUICK, DEFAULT, CALM, SMOOTH, PLAYFUL,
    SLOW`). Text has no `.size(px)` — use `.font(TextStyle::new(px, weight))`; `El::size(w, h)` is
    a box size. Full table: `references/core-api.md` "Theme tokens".
15. **Glass fails silently if stacked or opaque.** Never put glass on glass or glass behind body
    text; an opaque `.fill(..)` on `El::system_material` cancels the material on Windows/Wayland and
    hides it on macOS; native materials above `App::max_native_materials` (default 4) fall back to
    tint; `El::backdrop_blur` inside a faded/rotated/blurred ancestor only blurs that layer; always
    provide a solid/fallback under `Cx::system_reduced_transparency()`. Full rules and recipes:
    `references/liquid-glass.md`.
16. **Trimming features silently stubs APIs.** With `default-features = false` you must pick
    `full-runtime` or `flat-core`, a text engine and a GPU backend; `layer-effects` off flattens
    blur/shadows/masks/transforms (glass breaks), `desktop-shell` off stubs system materials/menus/tray,
    `virtual-list` off builds zero virtual rows, release headless flags need `tooling`. Audit with
    `cargo tree -e features -p <app>`; full table in `references/lean-builds-and-features.md`.
17. **Heavy visuals need scheduling.** Prewarm blur/layer pipelines
    (`App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR)`), scope backdrop blur to chrome rather
    than the whole window, keep custom `Compositor` `animating()` false when settled, and never
    animate blur/lens parameters by rebuilding `view` — animate live values or `presence`.
18. **No file I/O in the frame loop.** Keep reads, writes, and `stat` calls off the UI thread during
    frames, input, and animation — do slow work in `App::on_ready` or `rune::task::spawn` and hand
    results back with `Latest<T>` + `poll` or `AppHandle::update_if`.
19. **Idle windows draw nothing.** Stop requesting frames once motion and polling finish (`poll`
    returns `false`, `Compositor::animating()` is `false`); a window that keeps requesting frames
    stays awake and drains battery.
20. **Model multi-phase interaction with `rune::machine`.** Prefer an `enum` phase + step function
    and `Tx::wake_at` timers over clusters of booleans and timestamps.

## `rune-kit` in 10 lines

```rust
use rune::{Cx, El, col};
use rune_kit::{Button, ButtonVariant, Switch, root};

fn view(s: &App, cx: &mut Cx<App>) -> El {
    let k = rune_theme_opencode::kit(cx.system_dark()); // or Kit::neutral(dark)
    let mut layer = Vec::new();                         // anchored overlays go here
    let body = col()
        .child(Button::new("Save").variant(ButtonVariant::Contrast).on_press(|s: &mut App| s.save()).build(k))
        .child(Switch::new(s.sync).label("Sync").on_toggle(|s: &mut App| s.sync = !s.sync).build(k));
    root(body, layer)
}
```

Note: `Markdown` needs `rune-kit` feature `markdown` (not in defaults); `Studio` widgets ship behind
`rune-kit` default `studio` — trim with `default-features = false` (see `references/lean-builds-and-features.md`).

Conventions: non-overlay builders end in `.build(k)`; overlays take `.build(k, &mut layer)` and
return their trigger element; disabled controls drop handlers automatically; `.state(State::Hover |
Pressed | Focus | Disabled)` forces story states. Newer families include `AppBar`, `PullToRefresh`,
`Sortable`, `Timeline`, `NodeGraph`, `ZoomPan`, `WheelPicker`, `MediaViewer`, `Sheet`, `Drawer`,
`SwipeRow`, `NumberPad`, `FindBar`. Details in `references/rune-kit.md`.

## Reference files (load only what you need)

| File | Read when |
| --- | --- |
| `references/quickstart-and-project-setup.md` | Adding Rune to a project, pinning/mirrors/offline, feature flags, scaffold layout, prerequisites |
| `references/core-api.md` | Writing views: `El` builders, `Cx`/`Tx`, `App`/`AppSpec`, input, async, lists, modals, keys, a11y |
| `references/layout-and-styling.md` | Layout bugs, alignment, scrolling, text wrapping, theming, materials overview, `rune-kit` overview |
| `references/liquid-glass.md` | Building Apple-quality glass: design rules, three implementation tiers (system material / backdrop blur / `rune_fx` lens), recipes, parameters, performance and review checklist |
| `references/rune-kit.md` | Using `rune-kit` components: `Kit`, controls, overlays, shell, table/tree/markdown/diff/editor, node graph, timeline, media |
| `references/lean-builds-and-features.md` | Trimming binary/RAM with `default-features = false`, choosing `full-runtime` vs `flat-core`, per-feature stubs, `rune-kit` feature selection, lean build profile and runtime memory knobs |
| `references/recipes.md` | Copy-paste recipes for common app tasks (state, inputs, async, modal, virtual list, live values, glass, keys, theme, OS integration, tests) |
| `references/examples-catalog.md` | Need a working reference: map of every example to what it teaches, APIs, and headless commands |
| `references/headless-and-testing.md` | Headless CLI flags, input scripts, `Runtime` tests, a11y assertions, visual verification |
| `references/platforms-cli.md` | `rune` CLI, web/Android/iOS builds, hot reload, desktop integration, packaging |
| `references/architecture-and-contributing.md` | Understanding internals, crate map, frame pipeline, repo rules, recent direction |
| `references/verification-and-maintenance.md` | Source-first verification, `scripts/verify-skill.sh`, refreshing this skill after upstream moves |

When working on the Rune repository itself (not an app), read `<RUNE_ROOT>/AGENTS.md` in full before
editing.

## Repository map (paths under `<RUNE_ROOT>`)

- Core framework & headless runner: `crates/rune/README.md`
- Components: `crates/rune-kit/README.md`, `crates/rune-kit-core/src/**`, `crates/rune-headless/src/**`
- CLI: `crates/rune-cli/README.md`
- Architecture & contributor rules: `ARCHITECTURE.md`, `AGENTS.md`, `docs/memory.md`, `docs/rust-best-practices.md`
- Migration & platform guides: `REACT.md`, `ELECTRON.md`, `WEB.md`, `ANDROID.md`, `IOS.md`
- Examples: `examples/README.md`; effects/glass: `examples/lab`, `examples/showreel`, `examples/frosted-bar`, `examples/glass-card`
- Official thin in-repo skill: `skills/rune/SKILL.md`

## Keeping this skill fresh

- `<RUNE_ROOT>` mirrors upstream for syncing and reference. **Never edit repo files to maintain this
  skill**, and never create scratch repos/crates for verification — only read/run what is already in
  the checkout. Keep the user's local uncommitted changes untouched.
- After the user syncs (`git -C <RUNE_ROOT> merge --ff-only origin/dev`), run
  `bash scripts/verify-skill.sh` (from this skill's directory). It checks API names, token paths,
  crate names, example paths, and that the generated indexes match source. Source-only names are
  warnings (index lag); truly missing names are errors.
- Diff the official in-repo skill `<RUNE_ROOT>/skills/rune/SKILL.md` against this file; absorb any
  new official guidance into the matching section or reference.
- Skim `git -C <RUNE_ROOT> log <last-verified>..HEAD --format='%h %ad %s' --date=short -- crates/rune-el crates/rune-host crates/rune-kit-core crates/rune-runtime crates/rune-render-core docs examples skills`
  and `changelog/unreleased/`, update affected references/examples, then bump the "Last verified
  against" line above. Full checklist: `references/verification-and-maintenance.md`.
