# Rune architecture & contributing to the Rune repo

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and `examples-catalog.md`;
> `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run `scripts/verify-skill.sh`
> after upstream moves.

Source of truth: `<RUNE_ROOT>/ARCHITECTURE.md`, `AGENTS.md`, `PLAN.md`, `docs/memory.md`,
`docs/rust-best-practices.md`, `Cargo.toml`, `crates/rune/README.md`. Read `AGENTS.md` in full
before editing the repo — it is short and authoritative.

## Workspace crate map

Apps depend on `rune` alone; `crates/rune` re-exports the public APIs of the stack beneath it.
The old monolith was split: element tree and builders live in `rune-el`, the retained runtime in
`rune-runtime` (+ `-paint`, `-a11y`), renderer core/fx in `rune-render-core`/`rune-render-fx`, the
app host in `rune-host`, and `rune` itself keeps the public facade, platform hosts, tooling and
glue. Check `Cargo.toml` members before assuming a crate path.

**Foundation / zero-or-light-dependency base:**

- `rune-motion` — springs, transitions, `Scene`, motion tokens (`motion::*`, `Spring::*`); depends
  only on `rune-alloc`.
- `rune-layout` — iterative SoA retained layout engine (Flexbox, CSS Grid, Block) over `LayoutStore`.
- `rune-justify` — Knuth–Plass paragraph line breaking / word spacing.
- `rune-alloc`, `rune-libm`, `rune-rand`, `rune-time`, `rune-sha`, `rune-patch`, `rune-json`,
  `rune-toml`, `rune-base64`, `rune-deflate`, `rune-brotli`, `rune-http`, `rune-i18n`,
  `rune-log`, `rune-skops`, `procwatch` — allocation, utilities, codecs, HTTP, i18n, logging,
  process/alloc telemetry (libc only, no Rune dependency).
- `rune-core` — colour, tokens, themes, vector shapes, `machine`, clocks, tasks, `Tracked`, growth,
  `Live`, `Latest`, launch marks, app dirs, prefs; re-exports `tok`, `radius`, `space`, `type_`.
- `rune-paint` — resolved 128-byte device-pixel `Instance` ABI, shader consts, `LayerSpec`, packing.
- `rune-present` — frame timing, pose telemetry, frame pacing, presenters (`InlinePresenter`).
- `rune-gpu` — adapter selection, backend dispatch (Metal/DX12/Vulkan/wgpu/Noop), device logging,
  WGSL compiler path (`rune-wgsl`/`rune-wgsl-gpu`).
- `rune-image` — decoding, linear-light mips, pixel buffers, SVG/AVIF/JPEG/PNG/WebP/GIF/BMP/ICO/
  EXR/JXL/HEIF codecs, OS app icons and placement; Lottie image/cache types.
- `rune-vector` / `rune-svg` / `rune-shape` — vector paths, SVG parsing/stroking/rasterization,
  Lottie/Bodymovin playback (`rune-vector::lottie`, `LottieControl`/`LottieAnimation`).
- `rune-text` (+ `rune-text-fonts`, `rune-text-raster`, `rune-text-types`, `rune-font`) — shaping,
  layout, font discovery, glyph rasterization, icons; feature-gated `text-full` vs `text-system`.
- `rune-edit` — `TextEdit`, rich text, undo history, IME composition, keys/modifiers, HTML form.
- `rune-transfer` — clipboard/drag-out payload codecs and OS byte transport.
- `rune-media-surface` / `rune-media-av` — zero-copy native surfaces, video/audio playback, grading,
  streaming, thumbnails, recording (`rune-audio` for input/output devices).
- `rune-cpu-boot` — software CPU rasterizer for first frame, GPU-less fallback, CPU overlays and
  synchronous subtree captures.
- `rune-spell` / `rune-hunspell`, `rune-a11y`, `rune-shell`, `rune-speech`, `rune-dbus`,
  `rune-notify`, `rune-mac`, `rune-objc`, `rune-win-com`, `rune-window`, `rune-win32`,
  `rune-wayland`, `rune-x11`, `rune-xkb`, `rune-unix`, `rune-vk-ffi` — OS services, platform
  backends and windowing (first-party Win32/AppKit/Wayland/X11/Web/iOS/Android backends; no winit).
- `rune-el` — `El` tree and builder methods (`crates/rune-el/src/el/**`), `Cx`/`Tx`, text/visual/
  effect/backdrop/material APIs, event handlers, a11y properties.
- `rune-runtime`, `rune-runtime-paint`, `rune-runtime-a11y` — retained runtime, commit/measure/
  layout/paint, scroll, virtual lists, motion sampling, accessibility bridge/runtime.
- `rune-render-core`, `rune-render-fx`, `rune-staging` — renderer core, GPU effect passes and
  staging/upload; `rune-ref` scalar CPU reference renderer for differential tests.
- `rune-devtools`, `rune-headless`, `rune-preview`, `rune-register`, `rune-split-macro` — dev
  tooling, WAI-ARIA behavior primitives, preview bundles, distributed registration slices, wasm
  split macro.
- `rune-host` — `App`/`AppSpec` builders and options (`crates/rune-host/src/app/**`), window and
  overlay hosts, platform integration, `CpuFirst`, `prewarm_effects`, `blur_policy`.
- `rune` — public façade crate (re-exports the above), plus `window`/`overlay`/`platform`/`tooling`/
  `compose` hosts and app-facing modules (`crates/rune/src/**`).

**Companion / above `rune`:** `rune-kit` (facade over `rune-kit-core`, default `studio`),
`rune-kit-core` (canonical `Kit` + components), `rune-headless` (behavior primitives), `rune-mermaid`
(17 diagram types), `rune-highlights` (80 languages), `rune-markdown`, `rune-fx` (effects:
glow/pulses/electric/fire/motion blur/distort incl. `Lens`, fills, Lottie-independent),
`rune-light` (analytic lighting), `rune-knobs`, `rune-embed`, `rune-engine-dylib`/`rune-dylib`,
`rune-perf-monitor`, `rune-perf`, `rune-psychoscript`, `rune-ref`, `rune-cli` (`rune` binary),
`rune-update`/`rune-update-helper` (in-app updates), `rune-fs-watch`, `rune-codecs` (format
families), `rune-audio`, `rune-hunspell`, `rune-i18n`, `rune-mac`, `rune-notify`,
`themes/opencode` (`rune-theme-opencode`). Lottie is **not** a separate crate: its types live
in `rune-vector`/`rune-image` and are re-exported by `rune`.

## Frame pipeline (single-thread model)

Input dispatch, `poll`, `view`, layout, default animation sampling, and instance painting run
synchronously on the caller's thread (UI/main thread in windowed apps; calling thread in headless
runs/tests). Views never run just to animate: retained tracks, scroll physics, growth stacks, live
bindings, and reveals advance between commits without calling `view`.

Each drawn frame runs `RuntimeCore::frame_split` / `frame_step`
(`crates/rune-runtime/src/runtime/frame.rs`, with the runtime API in
`crates/rune-runtime/src/runtime/api/`):

1. **Clock & catch-up:** update logical/wall clock, step running motion forward so handlers and
   commits retarget from the frame's pose.
2. **Wakes, timers, `poll`, queued input:** due wake deadlines, hover delays, press repeat, edge
   scroll, autoscroll, touch holds, spellcheck ticks; then `poll`; then queued input actions. If a
   routed key/IME/file-drop arrives after state changed, an intermediate commit runs first.
3. **Commit (`Measurement` → `apply`):** if state/layout reads/viewport/virtual windows changed,
   `view` runs, `El` is flattened into the retained node array, text is shaped/measured, and
   `rune-layout` lays out; `apply` accepts only `Measured` and reconciles `rune_motion::Scene`,
   growth stacks, reveals, scroll viewports, live bindings, exiting nodes.
4. **Motion & paint (`step_motion` → `build`):** advance `Scene`, growth stacks, scroll momentum,
   reveals, text flights; emit flat `Vec<Instance>` (128-byte `#[repr(C)]` `Pod` device-pixel
   records) and hit-test lists.
5. **GPU render & present:** upload dirty glyph/image atlas regions + instance/uniform buffers via
   `rune-staging`; encode isolated layers, backdrop blurs, native video surfaces, custom
   `Compositor` passes; submit; present to the swap chain (or read back pixels headlessly).

Narrow worker-thread paths: Android Vulkan submit/present; macOS plain overlay wgpu submit/present;
opt-in threaded presenters (`rune-present`); macOS native Metal exclusive revocable `PoseOnly`
presentation lease. Slow work stays off the UI thread via `task::spawn`/`serve`, `Latest<T>`, image
decode jobs, media pipelines, `prewarm_gpu`, `App::prewarm_shaders`, and
`App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR | ..)`.

## State ownership

- `Runtime<S>` is generic over app state `S`, but almost all logic compiles once as non-generic
  methods on `RuntimeCore` (`crates/rune-runtime/src/runtime/`, `core_prefix` fields generated from
  `runtime_core_fields!`). `Runtime::split`/`split_mut` project disjoint borrows.
- Inside `RuntimeCore`, state lives in capability-owned subsystem structs, e.g. `tree`
  (`TreeState`), `hit` (`HitState`), `paint` (`PaintState`), `motion` (`MotionState`), `scroll`
  (`ScrollTables`), `frame` (`FrameState`), `commit` (`CommitState`), `pointer` (`PointerState`),
  `kbd` (`KeyboardState`), `edit` (`TextInputState`), `host` (`HostState`), plus `scene`, `text`,
  `images`, `instances`, `marks`, `surfaces`, clocks/env scalars.
- Modal/timed behaviors use `rune::machine`: one `enum State` carrying only valid data per phase and
  one pure `step(&mut State, Event) -> Effects<Effect>`; timed/async states carry an `Attempt`
  fencing token issued by `Seq` so stale timers/replies are ignored. Examples: focus, hover delays,
  press repeat, scroll modes, selection phases, overlay presence, shader variants, surface recovery.

## Repo commands (from `<RUNE_ROOT>`)

- Default members = core framework, libraries, CLI, theme; workspace-wide commands also build
  `rune-psychoscript` and `examples/psychoscript-panel`. `crates/rune-ref`, `rune-i18n` and
  `rune-psychoscript` are not default members: test them with `-p`.
- `cargo test -p rune -p rune-mermaid -p rune-kit --features rune-kit/markdown,rune-kit/mermaid`
- `cargo check --workspace --all-targets`
- `bash scripts/check-local.sh` — opt-in local checks (file sizes, folder shape, public-repo hygiene,
  `cargo clippy --lib --bins`; flags `--wasm`, `--hot`, `--features`, `--all`, `--tests`, `--strict`).
- Cargo aliases in `.cargo/config.toml`: `cargo lint`, `cargo lint-all`, `cargo check-wasm`,
  `cargo check-webgl`, `cargo check-hot`, `cargo check-gpu-tests`, `cargo check-win-material`,
  `cargo check-linux-noop`, `cargo test-fast`, `cargo test-quick` (uses the `test-quick` profile).
- Web: `cargo check-wasm` / `cargo check-webgl` (warnings stay warnings); strict: `cargo lint-wasm` /
  `cargo lint-webgl` (deny warnings in `rune`).
- GPU-counter/no-op tests: add `--features rune/test-gpu-counters,rune-gpu/test-gpu-counters` (plus
  `rune/test-gpu-noop` on Linux). GPU-less Linux: `RUNE_ALLOW_NO_GPU=1 cargo test -p rune ...`.
- Tests run in debug. `--release` strips symbols and disables incremental compilation. Benchmarks use
  `--profile perf` (keeps symbols). CI macOS tests run on schedule/`workflow_dispatch`, not per
  PR/push — don't add triggers back.
- API index: `python3 scripts/gen-api-index.py` (verify `--check`) after changing public methods on
  `El`, `Cx`, `Tx`, `App`, `AppSpec`; kit index: `docs/kit-api-index.md` (`--kit --check`).
- Scripts: `scripts/file-size.sh`, `scripts/folder-shape.sh`, `scripts/app-audit <repo>`,
  `scripts/motion-audit`, `scripts/check_rune_pins.py`, `scripts/web-build.sh`, `scripts/kit-diff.py`,
  `scripts/changelog-fold`, `scripts/build-release-lean.sh`, `scripts/check-agent-skill.py`
  (validates the in-repo `skills/` markdown links + API identifiers), `scripts/check_docs_sync.py`.

## Contribution rules (from `AGENTS.md`)

- Work on `dev`. `dev` is **fast-forward-only**: never force-push or rewrite it (apps pin revs).
- **Changelog:** any change that can move app output or break a build needs
  `changelog/unreleased/<YYYY-MM-DD>-<slug>.md` with one top-level bullet in `CHANGELOG.md` style;
  `scripts/changelog-fold` folds into `## dev`.
- **API index:** regenerate `docs/api-index.md` when adding/changing public methods on `El`, `Cx`,
  `Tx`, `App`, `AppSpec` and `docs/kit-api-index.md` for kit APIs (`scripts/gen-api-index.py`).
- **Docs sync:** when public API names, CLI commands, or examples change, update the matching README
  or guide; verify with `python3 scripts/check_docs_sync.py`. In-repo skill markdown under `skills/`
  is checked by `python3 scripts/check-agent-skill.py` (relative links resolve inside the repo;
  backticked `El::/Cx::/Tx::/App::/AppSpec::` identifiers must exist in `docs/api-index.md`).
- **File sizes:** Rust files under 800 non-test lines (`#[cfg(test)]` excluded), 1,500 hard cap;
  older violations in `scripts/file-size-exceptions.txt` with only-down ceilings. Tests live in
  sibling `tests.rs`/`*_tests.rs` under 1,000 lines. Before adding to a file over the cap, move the
  touched area into its own module in its own PR.
- **Folder shape:** `x.rs` beside 2+ `x_*.rs` → move into `x/`; folders warn >40 source files, error
  >60 (tests/examples/benches/bin skipped); old violations in `scripts/folder-shape-exceptions.txt`.
- **`lib.rs`:** keep `mod` and `pub use` lists one item per line, sorted.
- **Stability:** apps build `AppSpec`, `Env`, `PaletteSeed`, `TextStyle`, `RunOptions`, `ScrollSpec`,
  `Span`, `ByteFrame`, `SurfaceDraw`, `LayerSpec`, `WindowSpec<S>` as struct literals — adding a pub
  field breaks them; add a builder method instead. Extensible configs (`WindowOptions`,
  `OverlaySpec<T>`, `MaterialParams`) are `#[non_exhaustive]`/builder-based.
- **Features own state/keys/registrations:** new runtime state goes in the owning subsystem struct,
  not a flat `Runtime` field; plug in with one line.
- **State machines:** behavior with modes/phases = explicit `enum State` + pure `step` returning
  `Effects`; timers are events with `Attempt` + `Tx::wake_at`, fed back into `step` by `poll`.
- **Performance rules:** start slow work in `on_ready`; `poll` true only on visible change; read
  `Cx::layout_size` / `layout_with` not whole rects in `view`; `Tx::live_only()` for live-only
  handlers; `virtual_rows` + `memo` for lists; bound caches in entries and bytes (decoded pixels,
  not encoded); take numbers from `--profile perf` (paired alternating runs, median, keep outliers);
  no file I/O in the frame loop; no repeating background rewrite churn while idle; persistence APIs
  free of `std::fs`/`PathBuf` for wasm32.
- **Memory invariants (`docs/memory.md`):** keep hot struct sizes locked (e.g. `El == 160 B`,
  `Node == 144 B`, `NodeCold <= 160 B`, `Instance == 128 B`; check `docs/memory.md` for the full
  current table), rare fields in `Cold<*Rare>` boxes, bounded caches, three-tier cache trimming,
  `Gauge::heap` + `Lease` for Rust-heap telemetry, per-backend GPU rules.
- **Pixel stability:** never feed continuous spring state into viewport-global `SnapPhase`; keep
  text/icons/boxes free of ±1 device-pixel jitter at fractional scales (1.1×–2.0×); pixel-stability
  tests assert every frame with `set_paint_keep_strict(true)`; cancel-pair reels call
  `El::pixel_snap_offset(false)`; motion changes pass `scripts/motion-audit` with their scenario
  added; run the Pixel Stability Torture Matrix when touching snap/scroll/paint/text code.
- **Rust style (`docs/rust-best-practices.md`):** delegate generic public builders to non-generic
  `*_inner`; erase chunk-buffered I/O sinks; outline slow/error paths with `#[cold] #[inline(never)]`;
  `Box::pin` large cold sub-futures; `#[track_caller]` on invariant helpers; reuse capacity
  (`clone_from`, `mem::take`); `_else` lazy combinators; `sort_unstable*` on deterministic total
  order; strict provenance (`.addr()`, `with_addr`, `&raw const`/`&raw mut`); typed `objc2` over raw
  `msg_send!`; Win32 `lParam` buffers raw.
- **Public repo hygiene:** everything pushed stays public. Before committing run
  `git diff --cached | rg -n '/Users/|/private/var/|\.ts\.net|ses_[A-Za-z0-9]{20}'` and keep out
  secrets/tokens, home/temp paths, machine names/tailnet hostnames, session/chat/Slack links,
  private-session quotes, teammates' names on plans/opinions, private repos/branches, internal guide
  citations, agent handoff logs/benchmark dumps, unlinked generated videos/strips.
- **Security:** report privately per `SECURITY.md`; don't open public issues for vulnerabilities.
- **PRs:** maintainers don't take pull requests — have an agent open an issue describing bug/idea.

## Recent direction (context as of 2026-12-30)

- **Big crate extraction** (`#13612` and surrounding work): monolith split into `rune-el`,
  `rune-runtime` (+ `-paint`, `-a11y`), `rune-render-core`/`rune-render-fx`, `rune-host`,
  `rune-devtools`, `rune-present`, plus codec/font/media splits; `rune` is now the façade/backend
  host. Docs assets/paths were updated to match — prefer current `AGENTS.md`/`Cargo.toml`.
- **Materials & rendering:** `BackdropBlur` colour matrices (saturate/contrast/brightness) on
  `El::backdrop_blur`; `PrewarmEffects::BACKDROP_BLUR` pre-warms both plain and filtered blur
  pipelines; `BackdropBlurBatching::{Exact, Auto, ElementBounds}`; `BlurPolicy::{Always, Auto,
  Disabled}` honours CPU/software tiers and Reduce Transparency; `SystemMaterial::Backdrop` +
  `MaterialParams`; `WindowBackdrop::{Mica, MicaAlt, Acrylic, Blur}`; `El::effect_backdrop_bounded/
  rect/coalesce`, `El::effect_fallback`, `El::effect_applies_opacity`; `El::blur_mask`,
  `El::clip_path`, `El::render_effect`.
- **New surfaces/APIs:** Lottie/Bodymovin playback (`LottieCache`, `LottieControl`, `lottie(..)`,
  `lottie_static(..)`) with `examples/lottie-lab`; subtree captures (`Tx::capture_el*`,
  `Tx::capture_el_with`), frame capture; drag-in/drop offers (`Tx::drag_in`, `El::on_drop_offer`,
  `El::preview_drop_uris`); find/copy links (`Tx::find_links`, `Tx::copy_find`, `Tx::read_find`,
  `Runtime::links`); clipboard format tokens (`Tx::copy_formats_with_token`, `read_clipboard_format_with`);
  text tuning/word break/ellipsis/stroke/shadow ranges (`App::text_tuning`, `El::word_break`,
  `El::text_wrap`, `El::ellipsis`, `El::text_stroke_range`, `El::text_shadow_range`); key scrolling and
  scroll physics (`El::key_scroll`, `El::scroll_physics`); focus reveal (`App::focus_reveal`,
  `Tx::focus_and_reveal`); crash capture (`App::capture_crashes`, `App::on_crash`); windowless at
  login, offscreen placement, `on_shake`, `on_screenshot`, `on_input_source_change`.
- **Kit:** `AppBar` (collapse/enter-always/pinned modes), `PullToRefresh`, `Sortable` list,
  `Timeline`, `NodeGraph` (labels, read-only ports, zoom-to-rect/box-zoom marquee, pan on read-only
  nodes, RTL unmirrored layers), `ZoomPan`, `WheelPicker`, `MediaViewer`, `NumberPad`, `Sheet`,
  `Drawer`, `SwipeRow`, `FindBar`, `TableBleed`/`TableShrink`, `TextStep`, `AlertKind`.
- **Platform/tooling:** `rune check --a11y` static view scan (`rune-a11y-allow(...)` suppressions);
  `rune preview`, `rune capture`, `rune replay`, `rune inspect` (stdio MCP over `--inspect-socket`),
  `rune split`, `rune strip-panics`; in-app updates for Linux `.deb` (`rune-update`); WebM VP9 alpha
  via runtime libvpx; Windows HDR10 / D3D12 zero-copy video handoff; X11 no-DRI3 transparent CPU
  fallback; iOS triple-tap edit menu; Android logcat stdio redirect; IME preedit scroll fixes.
- Use `git log --since="24 hours ago" --format='%h %ad %an %s' --date=format:'%m-%d %H:%M'` and
  `changelog/unreleased/` to see what's new.

## Where to look when extending Rune

| Need | Look at |
| --- | --- |
| Public builder methods | `docs/api-index.md` (generated), `crates/rune-el/src/el/**`, `crates/rune-host/src/app/**` |
| Kit components & API | `docs/kit-api-index.md`, `crates/rune-kit-core/src/**`, `crates/rune-headless/src/**`, `examples/kit-gallery` |
| Runtime/commit/paint | `crates/rune-runtime/src/**`, `crates/rune-runtime-paint/src/**`, `crates/rune-el/src/runtime/**` |
| Renderer/shaders | `crates/rune-render-core/src/**`, `crates/rune-render-fx/src/**`, `crates/rune-gpu/**`, `crates/rune-paint/**` |
| Effects & lighting | `crates/rune-fx/src/**`, `crates/rune-light/src/**`, `examples/lab`, `examples/showreel` |
| Platform hosts | `crates/rune/src/{window,platform,overlay}/**`, `crates/rune-host/src/**`, `crates/rune-window/**` |
| Text/fonts/vector | `crates/rune-text/**`, `crates/rune-font/**`, `crates/rune-vector/**`, `crates/rune-svg/**` |
| Layout | `crates/rune-layout/src/**` |
| Memory invariants | `docs/memory.md` |
| Direction / milestones | `PLAN.md`, `research/` |
| Changelog | `changelog/unreleased/`, `CHANGELOG.md` |
| Examples to copy | `examples/README.md` -> `hello`, `todo`, `settings`, `react-port`, `kit-gallery`, `live-values`, `shapes`, `overlay`, `web-hello`, `web-split`, `video-player`, `lab`, `frosted-bar`, `lottie-lab` |
