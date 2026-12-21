---
name: rune
description: "Use when building, debugging, testing, or reviewing a UI app made with Rune (anomalyco/rune, the GPU-rendered Rust UI framework — not the Rune scripting language). Rune is pre-1.0 and changes fast (breaking changes common, no stable release); this skill verifies against current source and compiled examples. Covers `rune`, `rune-kit`, `AppSpec`/`App`, `El`/`Cx`/`Tx`, layout and alignment traps, headless verification (`--snap`, `--tree`, `--script`, `Runtime` tests), `rune new`/`rune dev`/`rune bundle`, web/Android/iOS, and working inside the rune repo itself. Keywords: rune, rune-ui, rune-kit, rune_kit, rune_theme_opencode, AppSpec, El, Cx, Tx, Runtime, headless, snapshot, examples, anomalyco/rune."
---

# Rune — Rust GPU-rendered UI framework (anomalyco/rune)

> Community, unofficial agent skill for building with **Rune** (`github.com/anomalyco/rune`).
> Rune is **not** the Rune scripting language (`rune-rs`).
>
> **Rune is pre-1.0 and moves extremely fast.** Expect hundreds of commits per day on `dev`,
> frequent **breaking changes, renames, and removals**, and **no stable release** (do not assume
> crates.io semver; pin a `dev` rev or use a local path). Prose docs — and even generated indexes —
> can lag the source. **Never trust memorized APIs: verify against the current source and compiled
> examples.**
>
> **Last verified against:** `dev` @ `1b5291f316` (2026-12-21). This skill is a map, not the
> territory. See `references/verification-and-maintenance.md` and re-run `scripts/verify-skill.sh`
> after updating.

Rune is a native GPU-rendered Rust UI framework (macOS, Windows, Linux, iOS, Android, web/wasm32)
with its own renderer, text stack, layout engine (Flexbox/Grid/Block), analytic springs,
accessibility bridges, and **headless agent tooling**. Every app can run headless: render to PNG,
dump the element/accessibility tree, and be driven with scripted input.

## First: get the current Rune source (local first, network last)

Because Rune changes constantly, read the **current** source and examples before writing code.
Resolve a checkout root (`<RUNE_ROOT>`) in this order — prefer local/offline to avoid network
flakiness:

1. **Reuse local source if present.** Check, in order:
   - `$RUNE_ROOT` environment variable;
   - `local-repo.txt` in this skill's directory (one path per line; **gitignored** — when the user
     gives you a checkout path, save it there for future sessions);
   - current directory or ancestors containing `crates/rune/Cargo.toml`;
   - Cargo's cached git checkout: `$CARGO_HOME/git/checkouts/rune-*/**` (or `~/.cargo/git/checkouts/...`);
   - Cargo registry source snapshot: `$CARGO_HOME/registry/src/*/rune-ui-*/` (crates.io dev snapshots;
     may be a partial/flattened layout without `examples/`).
   If it is a git clone of `anomalyco/rune`, update it to latest `dev` (ask first if the working
   tree has uncommitted changes; never discard them):
   `git -C <RUNE_ROOT> fetch origin dev && git -C <RUNE_ROOT> merge --ff-only origin/dev`.
   Then read everything directly from `<RUNE_ROOT>` — no network needed.
2. **If no local source is found, ask the user** (one short question) which option they want:
   - **(a)** they already have a Rune checkout — ask for its path (then save it to `local-repo.txt`);
   - **(b)** you may **shallow-clone** one for them:
     `git clone --depth 1 --branch dev https://github.com/anomalyco/rune <dir>`
     (suggest `~/rune` or a workspace-local dir; save the path to `local-repo.txt`; use
     `git fetch --unshallow` only if history is needed);
   - **(c)** no clone — use Cargo's cached git checkout / registry source from step 1 read-only;
   - **(d)** no local copy — fall back to GitHub over the network (step 3).
   Do not clone, or write outside the workspace, without the user's permission.
3. **Network fallback** (only if the user declines a clone and no cache exists): use `gh` if
   available (`gh repo clone anomalyco/rune <dir> -- --depth 1 --branch dev`, or
   `gh api repos/anomalyco/rune/contents/<path>?ref=dev`), or `curl` raw files
   (`https://raw.githubusercontent.com/anomalyco/rune/dev/<path>`), or the GitHub web pages.
   Latest rev: `git ls-remote https://github.com/anomalyco/rune dev` or
   `gh api repos/anomalyco/rune/commits/dev --jq .sha`. Network may be unstable — retry, or ask the
   user to clone once locally.

Throughout this skill, `<RUNE_ROOT>` is the resolved checkout root and repo-relative paths
(`crates/...`, `examples/...`, `docs/...`) live under it. In shell snippets set
`RUNE_ROOT=/path/to/rune` and use `$RUNE_ROOT` (or substitute the path). **Never edit
`<RUNE_ROOT>` to maintain this skill** — it mirrors upstream. Keep machine-specific paths only in
`local-repo.txt` (gitignored), never in committed files.

## Golden rules

1. **Docs can lag code — verify against source.** Grep the generated index first
   (`rg "El::your_method" <RUNE_ROOT>/docs/api-index.md` or `docs/kit-api-index.md`), then
   confirm in the Rust source when unsure (`crates/rune-el/src/el/**`, `crates/rune-host/src/app/**`,
   `crates/rune-el/src/runtime/cx.rs`, `crates/rune-el/src/el/tx*`, `crates/rune-kit-core/src/**`)
   or a compiled example. If the index and source disagree, **source wins**; the index can be
   regenerated/checked with `python3 <RUNE_ROOT>/scripts/gen-api-index.py --check`.
   Invented methods are the #1 failure.
   **Check the namespace, not just the identifier.** A grep hit for `BOUNCY` in `spring.rs` does
   not make it a `motion::` token: `motion::*` (rune-motion `tokens.rs`) and `Spring::*`
   (associated consts) are different namespaces. Resolve `pub mod` / `pub use .. as` for every
   `module::NAME` path before writing it, and never extrapolate siblings from a `{A, ...}` list —
   token modules are closed lists (see `references/core-api.md` "Theme tokens").
   Preflight your own app code before the first (slow) cold build:
   `python3 <skill>/scripts/check-api-names.py --app src/main.rs`.
2. **Pin Rune to a `dev` revision** (or a local `path` while developing). `dev` is
   fast-forward-only and never rewritten. Every Rune dependency and `[patch.crates-io]` entry must
   use the same URL and same `rev`.
3. **Verify headlessly before claiming done.** `cargo test` for behavior + `--snap`/`--tree` for
   rendering. Actually look at the PNG (attach/read the image) — a passing build does not mean the
   layout is right.
4. **Prefer compiled examples over prose.** When unsure how to build something, find the closest
   example under `<RUNE_ROOT>/examples` or `<RUNE_ROOT>/crates/rune-kit/examples`, read its `src/` and
   tests, run it headlessly, then adapt it. Examples are workspace members built/tested in CI, so
   they are the most reliable reference when docs lag. Full catalog: `references/examples-catalog.md`.
5. **Read the live repo docs for depth** (progressive disclosure — don't load everything at once):
   - `<RUNE_ROOT>/crates/rune/README.md` — core model, layout traps, agent tooling, key routing
   - `<RUNE_ROOT>/examples/README.md` — runnable examples grouped by topic + headless commands
   - `<RUNE_ROOT>/REACT.md` — React → Rune mapping and "habits that bite"
   - `<RUNE_ROOT>/crates/rune-kit/README.md` — component library
   - `<RUNE_ROOT>/crates/rune-cli/README.md` — `rune new/dev/check/pins/bundle/android`
   - `<RUNE_ROOT>/WEB.md`, `ANDROID.md`, `IOS.md`, `ELECTRON.md` — platform guides
   - `<RUNE_ROOT>/ARCHITECTURE.md`, `AGENTS.md`, `docs/memory.md`, `docs/rust-best-practices.md` — internals/contributing

## Quickstart: a new Rune app

**Best path — scaffold with the CLI** (from `<RUNE_ROOT>` or installed):

```sh
# from a local checkout (no install needed):
cargo run --manifest-path <RUNE_ROOT>/crates/rune-cli/Cargo.toml -- new my-app --path <RUNE_ROOT>
# or install once:
cargo install --git https://github.com/anomalyco/rune --rev <dev-rev> rune-cli
rune new my-app
cd my-app && rune dev
```

`rune new` generates: `Cargo.toml` (pinned `rune`, `[features] hot = ["rune/hot"]`,
`[profile.rune-hot]`), `rune.toml`, `src/main.rs` (state + `AppSpec` + a headless spring test),
`src/view.rs` (live-patchable under `rune dev`).

**Manual dependency:**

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

Rune ships zero vendored crates and needs no `[patch.crates-io]` entries. See
`references/quickstart-and-project-setup.md` for mirrors/offline, Linux packages, feature flags,
and the full companion-crate list.

**Minimal app (complete):**

```rust
use rune::tok::{self, motion, type_};
use rune::{AppSpec, Cx, El, col, el, text};

#[derive(Default)]
struct State {
    on: bool,
}

fn view(s: &State, cx: &mut Cx<State>) -> El {
    let dark = cx.system_dark();
    let t = tok::theme(dark);
    let knob = el()
        .key("knob")
        .size(18.0, 18.0)
        .radius(9.0)
        .fill(t.knob)
        .absolute(if s.on { 18.0 } else { 2.0 }, 2.0);
    let switch = el()
        .key("switch")
        .role("switch")
        .label("Lights")
        .checked(s.on)
        .focusable(true)
        .size(38.0, 22.0)
        .radius(11.0)
        .fill(if s.on { tok::accent(0, dark) } else { t.control_off })
        .motion(motion::SNAPPY)
        .on_press(|s: &mut State| s.on = !s.on)
        .child(knob);
    col()
        .w_full()
        .h_full()
        .center()
        .gap(16.0)
        .fill(t.bg)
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

**Verify it headlessly** (debug builds include the headless CLI automatically; release builds need
`features = ["tooling"]`):

```sh
# Before the first (slow) cold build: preflight token paths in your own code (no compile needed)
python3 <skill>/scripts/check-api-names.py --app src/main.rs
cargo run -- --snap target/app.png --scene on      # render a PNG, then LOOK at it
cargo run -- --tree target/tree.json               # element/layout/a11y tree
cargo run -- --script script.json --frames 24 --every 3 --strip target/strip.png
cargo test                                         # headless Runtime tests, no display needed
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
| 60-120 Hz live values without commits | `examples/live-values/src/main.rs` |
| Windows, tray, menus, dialogs, notifications | `examples/electron-port/src/{main,desktop}.rs`, `examples/launcher` |
| Drag/drop/clipboard, canvas/shapes, web, overlays | `examples/{drop-files,drag-out,rich-clipboard,shapes,sketch,web-hello,overlay}` |

More (40+ app examples, all `rune-kit` examples, low-level probes, exact headless commands):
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
| Theme | `tok::theme(dark)`, `tok::accent(i, dark)`, `type_::{TITLE,BODY,LABEL}`, `radius::*`, `motion::*` |
| Components | `rune-kit` (`Button`, `Switch`, `Select`, `TextInput`, `Dialog`, `Menu`, `Tree`, `Table`, `Markdown`, `DiffView`, ...) |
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
4. **Alignment axes:** `.items_center()` / `.center_y()` = cross axis (`align-items`); in a
   `col()` they center **horizontally**. `.justify_center()` = main axis. `.center()` = both.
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
14. **Token modules are closed lists; associated consts live on the type.** `motion::SNAPPY` exists, but
    `BOUNCY` is not a `motion::` token — it is `Spring::BOUNCY` (`Spring::new(secs, bounce)` for custom).
    `type_::{BODY, LABEL, SECTION, TITLE, MONO_CAPTION}`, `radius::{SM, MD, LG}`,
    `space::{S1, S2, S3, S6}`; `motion::{INSTANT, SNAP, SETTLE, REFLOW, GLIDE, MORPH, POP, DRIFT,
    CAMERA, LEAD}` (+ `*_EXIT` pairs and aliases `SNAPPY, QUICK, DEFAULT, CALM, SMOOTH, PLAYFUL,
    SLOW`). Text has no `.size(px)` — use `.font(TextStyle::new(px, weight))`; `El::size(w, h)` is
    a box size. Full table: `references/core-api.md` "Theme tokens".

## `rune-kit` in 10 lines

```rust
use rune::tok;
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

Conventions: non-overlay builders end in `.build(&k)`; overlays take `.build(&k, &mut layer)` and
return their trigger element; disabled controls drop handlers automatically; `.state(State::Hover |
Pressed | Focus | Disabled)` forces story states. Details in `references/layout-and-styling.md`.

## Reference files (load only what you need)

| File | Read when |
| --- | --- |
| `references/quickstart-and-project-setup.md` | Adding Rune to a project, pinning/mirrors/offline, feature flags, scaffold layout, prerequisites |
| `references/core-api.md` | Writing views: `El` builders, `Cx`/`Tx`, `App`/`AppSpec`, input, async, lists, modals, keys, a11y |
| `references/layout-and-styling.md` | Layout bugs, alignment, scrolling, text wrapping, theming, `rune-kit` overview |
| `references/rune-kit.md` | Using `rune-kit` components: `Kit`, buttons/inputs/selects, dialogs/menus/toasts, table/tree/markdown/diff/shell |
| `references/recipes.md` | Copy-paste recipes for common app tasks (state, inputs, async, modal, virtual list, live values, keys, theme, OS integration, tests) |
| `references/examples-catalog.md` | Need a working reference: map of every example to what it teaches, APIs, and headless commands |
| `references/headless-and-testing.md` | Headless CLI flags, input scripts, `Runtime` tests, a11y assertions, visual verification |
| `references/platforms-cli.md` | `rune` CLI, web/Android/iOS builds, hot reload, desktop integration, packaging |
| `references/architecture-and-contributing.md` | Understanding internals, crate map, frame pipeline, repo rules, recent direction |
| `references/verification-and-maintenance.md` | Source-first verification, `scripts/verify-skill.sh`, refreshing this skill after upstream moves |

When working on the Rune repository itself (not an app), also read `<RUNE_ROOT>/AGENTS.md` in
full before editing.

## Keeping this skill fresh

- `<RUNE_ROOT>` mirrors upstream for syncing and reference. **Never edit repo files to maintain
  this skill**, and never create scratch repos/crates for verification — only read/run what is
  already in the checkout. Keep the user's local uncommitted changes untouched.
- After the user syncs (`git -C <RUNE_ROOT> pull --ff-only` or `merge --ff-only origin/dev`), run
  `bash scripts/verify-skill.sh` (from this skill's directory; it resolves `<RUNE_ROOT>` via arg,
  `$RUNE_ROOT`, `local-repo.txt`, cwd, or Cargo cache). It checks API names, example paths, and that
  the generated indexes match source. Source-only names are warnings (index lag); truly missing
  names are errors.
- Skim `git -C <RUNE_ROOT> log <last-verified>..HEAD -- crates/rune-el crates/rune-host crates/rune-kit-core docs examples`
  and `changelog/unreleased/`, update affected references/examples, then bump the "Last verified
  against" line above. Full checklist: `references/verification-and-maintenance.md`.
- If you update this skill after Rune changes, also update the repo's published copy (see
  `README.md`) and keep machine-specific paths out of committed files.
