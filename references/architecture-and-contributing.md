# Rune architecture & contributing to the Rune repo

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Source of truth: `<RUNE_ROOT>/ARCHITECTURE.md`, `AGENTS.md`, `PLAN.md`, `docs/memory.md`,
`docs/rust-best-practices.md`, `Cargo.toml`, `crates/rune/README.md`. Read `AGENTS.md` in full
before editing the repo — it is short and authoritative.

## Workspace crate map

Apps depend on `rune` alone; `crates/rune` re-exports the public APIs of the core stack beneath it.

**Zero-Rune-dependency base crates:**

- `rune-motion` — analytic springs, tweens, decay, presence transitions, `Scene`
- `rune-layout` — zero-dependency `#![forbid(unsafe_code)]` iterative SoA retained layout engine
  (Flexbox, CSS Grid, Block) over `LayoutStore`
- `rune-justify` — Knuth–Plass paragraph line breaking / word spacing
- `procwatch` — process footprint, per-thread CPU, counting allocator, gauges, loopback JSON
- `rune-highlights` — build-time-translated syntax highlighters (80 languages)
- `rune-notify` — OS notifications (macOS/iOS `UNUserNotificationCenter`, Android `NotificationManager`
  over JNI, Windows toast, Linux XDG portal)
- `rune-preview` — static-first story preview bundle schema, HTML/SVG sanitizer, diff engine
- `rune-register` — self-registration macros (`linkme`)

**Core stack beneath `rune`:**

- `rune-core` — colours, tokens, themes, vector shapes, `machine`, clocks, `task`, `Tracked`, growth,
  `Live`, `Latest`, launch marks, app dirs, prefs
- `rune-paint` — resolved 128-byte device-pixel `Instance` ABI, shader consts, `LayerSpec`, packing,
  bounds, translation tables (no GPU/runtime/windowing)
- `rune-present` — zero-GPU/windowing presentation engine (`InlinePresenter`, `ThreadedPresenter`),
  retained-layer bridge, frame pacing
- `rune-gpu` — adapter selection, backend dispatch (Metal native `metal-backend`, DX12, Vulkan/wgpu,
  WebGPU), device error logging
- `rune-image` — content-addressed decoding, linear-light mips, shelf atlas, SVG/AVIF/JXL codecs, icons
- `rune-text` / `rune-text-fonts` / `rune-text-raster` / `rune-text-types` / `rune-font` / `rune-shape`
  — Parley shaping/layout, font discovery, glyph rasterization (CoreGraphics-matched smoothing,
  DirectWrite, Windfoil outlines), icon rendering
- `rune-edit` — single-line/rich `TextEdit`, undo, IME composition, key events, HTML import/export
- `rune-transfer` — clipboard + drag-out payload codecs and OS byte transport
- `rune-media-surface` — zero-copy native surfaces (macOS `IOSurface`, Windows D3D shared textures,
  Linux dmabufs, Android `AHardwareBuffer`, web external textures), refcounted frame handles
- `rune-media-av` — video/audio playback, grading, streaming, thumbnails, voice, recording
- `rune-cpu-boot` — software CPU rasterizer for first frame / GPU-less fallback / CPU overlays /
  synchronous subtree captures
- `rune-svg`, `rune-vector`, `rune-mermaid` — SVG parsing/stroking/rasterization, vector paths, 17
  native Mermaid diagram types
- `rune` — element tree (`el`), retained runtime/commit/paint (`runtime`), GPU renderer/shaders
  (`render`, `shaders`), native window/overlay/web/embedded hosts (`window`, `overlay`, `platform`),
  accessibility (`a11y`), headless tooling (`tooling`)
- `rune-window`, `rune-win32`, `rune-wayland`, `rune-x11`, `rune-xkb`, `rune-objc`, `rune-mac`,
  `rune-win-com`, `rune-dbus`, `rune-a11y`, `rune-shell`, `rune-speech`, `rune-spell`, `rune-hunspell`
  — platform backends and OS services
- `rune-wgsl` / `rune-wgsl-gpu` — WGSL → SPIR-V/HLSL/MSL compiler/caching
- `rune-render-core`, `rune-render-fx`, `rune-staging`, `rune-host`, `rune-runtime`,
  `rune-runtime-paint`, `rune-runtime-a11y`, `rune-devtools`, `rune-headless`
- Codecs & utilities: `rune-codecs`, `rune-jpeg`, `rune-webp`, `rune-gif` (in codecs), `rune-png` (in
  codecs), `rune-bmp/ico` (codecs), `rune-exr`, `rune-avif-parse`, `rune-zstd`, `rune-deflate`,
  `rune-brotli`, `rune-base64`, `rune-sha`, `rune-patch`, `rune-json`, `rune-toml`, `rune-url`,
  `rune-http`, `rune-time`, `rune-rand`, `rune-unicode`, `rune-i18n`, `rune-libm`, `rune-alloc`,
  `rune-embed`, `rune-psychoscript`

**Above / beside `rune`:** `rune-headless` (design-system-agnostic WAI-ARIA behavior primitives),
`rune-kit-core` (canonical `Kit` + components), `rune-kit` (facade), `rune-mermaid`, `rune-knobs`,
`rune-embed` (external-runtime embedding API), `rune-perf-monitor`, `rune-psychoscript`,
`rune-theme-opencode`, `rune-ref` (scalar CPU reference renderer for differential tests), `rune-fx`,
`rune-light`, `rune-mac`, `rune-perf`, `rune-cli` (`rune` binary), `procwatch`, `rune-fs-watch`.

## Frame pipeline (single-thread model)

Input dispatch, `poll`, `view`, layout, default animation sampling, and instance painting run
synchronously on the caller's thread (UI/main thread in windowed apps; calling thread in headless
runs/tests). Views never run just to animate: retained tracks, scroll physics, growth stacks, live
bindings, and reveals advance between commits without calling `view`.

Each drawn frame runs `RuntimeCore::frame_split` / `frame_step` (`crates/rune/src/runtime/frame.rs`):

1. **Clock & catch-up:** update logical/wall clock, step running motion forward (`catch_up_motion`)
   so handlers/commits retarget from the frame's pose.
2. **Wakes, timers, `poll`, queued input:** due wake deadlines, hover delays, press repeat, edge
   scroll, autoscroll, touch holds, spellcheck ticks; then `poll`; then queued input actions. If a
   routed key/IME/file-drop arrives after state changed, an intermediate commit runs first.
3. **Commit (`Measurement` → `apply`):** if state/layout reads/viewport/virtual windows changed,
   `RuntimeCore::measure` runs `view`, flattens `El` into the retained node array, shapes/measures
   text, runs `rune-layout`; `RuntimeCore::apply` accepts only `Measured` and reconciles
   `rune_motion::Scene`, growth stacks, reveals, scroll viewports, live bindings, exiting nodes.
4. **Motion & paint (`step_motion` → `build`):** advance `Scene`, growth stacks, scroll momentum,
   reveals, text flights; `self.build()` emits flat `Vec<Instance>` (128-byte `#[repr(C)]` `Pod`
   device-pixel records) and hit-test lists.
5. **GPU render & present:** upload dirty glyph/image atlas regions + instance/uniform buffers via
   `rune-staging`; encode isolated layers, backdrop blurs, native video surfaces, custom `Compositor`
   passes; submit; present to swap chain (or read back pixels headlessly).

Narrow worker-thread paths: Android Vulkan submit/present; macOS plain overlay wgpu submit/present;
opt-in `El::retained_layer` `ThreadedPresenter`; macOS native Metal exclusive revocable
`PoseOnly` presentation lease. Slow work stays off UI thread via `task::spawn`/`serve`, `Latest<T>`,
image decode jobs, media pipelines, and `prewarm_gpu` pipeline compilation.

## State ownership

- `Runtime<S>` is generic over app state `S`, but almost all logic compiles once as non-generic methods
  on `RuntimeCore`. Both are `#[repr(C)]` generated from `runtime_core_fields!`; compile-time
  `offset_of!` assertions prove shared prefix offsets and that the `S` tail starts at/after
  `size_of::<RuntimeCore>()`. `Runtime::split`/`split_mut` project disjoint borrows.
- Inside `RuntimeCore`, state lives in capability-owned subsystem structs: `tree` (`TreeState`),
  `hit` (`HitState`), `paint` (`PaintState`), `motion` (`MotionState`), `scroll` (`ScrollTables`),
  `frame` (`FrameState`), `commit` (`CommitState`), `pointer` (`PointerState`), `kbd`
  (`KeyboardState`), `edit` (`TextInputState`), `host` (`HostState`), plus `scene`, `text`, `images`,
  `instances`, `marks`, `surfaces`, clocks/env scalars.
- Modal/timed behaviors use `rune::machine`: one `enum State` carrying only valid data per phase and
  one pure `step(&mut State, Event) -> Effects<Effect>`; timed/async states carry an `Attempt` fencing
  token issued by `Seq` so stale timers/replies are ignored. Examples: focus, hover delays, press
  repeat, scroll modes, selection phases, overlay presence, shader variants, surface recovery.

## Repo commands (from `<RUNE_ROOT>`)

- Default members = core framework, libraries, CLI, theme (`examples/psychoscript-panel` etc. excluded; pass
  `--workspace` or `-p <crate>` to include).
- `cargo test -p rune -p rune-mermaid -p rune-kit --features rune-kit/markdown,rune-kit/mermaid`
- `cargo check --workspace --all-targets`
- `bash scripts/check-local.sh` — opt-in local checks (file sizes, folder shape, public-repo hygiene,
  `cargo clippy --lib --bins`; flags `--wasm`, `--hot`, `--features`, `--all`, `--tests`, `--strict`)
- Cargo aliases in `.cargo/config.toml`: `cargo lint`, `cargo lint-all`, `cargo check-wasm`,
  `cargo check-webgl`, `cargo check-hot`, `cargo check-gpu-tests`, `cargo check-win-material`,
  `cargo check-linux-noop`, `cargo test-fast`, `cargo test-quick` (uses `test-quick` profile).
- Web: `cargo check-wasm` / `cargo check-webgl` (warnings as warnings); strict: `cargo lint-wasm` /
  `cargo lint-webgl`.
- GPU-counter/no-op tests: add `--features rune/test-gpu-counters,rune-gpu/test-gpu-counters` (plus
  `rune/test-gpu-noop` on Linux). GPU-less Linux: `RUNE_ALLOW_NO_GPU=1 cargo test -p rune ...`.
- Tests run in debug; `--release` strips symbols and disables incremental compilation. Benchmarks use
  `--profile perf`. CI macOS tests run on schedule/`workflow_dispatch`, not per PR/push — don't add
  triggers back.
- API index: `python3 scripts/gen-api-index.py` (verify `--check`) after changing public methods on
  `El`, `Cx`, `Tx`, `App`, `AppSpec`. Kit index: `docs/kit-api-index.md`.
- Scripts: `scripts/file-size.sh`, `scripts/folder-shape.sh`, `scripts/app-audit <repo>`,
  `scripts/motion-audit`, `scripts/check_rune_pins.py`, `scripts/web-build.sh`,
  `scripts/kit-diff.py`, `scripts/changelog-fold`, `scripts/build-release-lean.sh`.

## Contribution rules (from `AGENTS.md`)

- Work on `dev`. `dev` is **fast-forward-only**: never force-push or rewrite it (apps pin revs).
- **Changelog:** any change that can move app output or break a build needs
  `changelog/unreleased/<YYYY-MM-DD>-<slug>.md` with one top-level bullet in `CHANGELOG.md` style;
  `scripts/changelog-fold` folds into `## dev`.
- **API index:** regenerate `docs/api-index.md` when adding/changing public methods on `El`, `Cx`,
  `Tx`, `App`, `AppSpec`.
- **File sizes:** Rust files under 800 non-test lines (`#[cfg(test)]` excluded), 1,500 hard cap; older
  violations in `scripts/file-size-exceptions.txt` with only-down ceilings. Put tests in sibling
  `tests.rs`/`*_tests.rs`, under 1,000 lines. Before adding to a file over the cap, move the touched
  area into its own module in its own PR.
- **Folder shape:** `x.rs` beside 2+ `x_*.rs` → move into `x/`; folders warn >40 source files, error
  >60 (tests/examples/benches/bin skipped); old violations in `scripts/folder-shape-exceptions.txt`.
- **`lib.rs`:** keep `mod` and `pub use` lists one item per line, sorted.
- **Stability:** apps build `AppSpec`, `Env`, `PaletteSeed`, `TextStyle`, `RunOptions`, `ScrollSpec`,
  `Span`, `ByteFrame`, `SurfaceDraw`, `LayerSpec`, `WindowSpec<S>` as struct literals — adding a pub
  field breaks them; add a builder method instead. Extensible configs (`WindowOptions`,
  `OverlaySpec<T>`) are `#[non_exhaustive]` with `pub(crate)` fields + builders.
- **Features own state/keys/registrations:** new runtime state goes in the owning subsystem struct, not
  a flat `Runtime` field; plug in with one line.
- **State machines:** behavior with modes/phases = explicit `enum State` + pure `step` returning
  `Effects`; timers are events with `Attempt` + `Tx::wake_at`, fed back into `step` by `poll`.
- **Performance rules:** start slow work in `on_ready`; `poll` true only on visible change; read
  `Cx::layout_size` / `layout_with` not whole rects in `view`; `Tx::live_only()` for live-only
  handlers; `virtual_rows` + `memo` for lists; bound caches in entries and bytes (decoded pixels, not
  encoded); take numbers from `--profile perf` (paired alternating runs, median, keep outliers); no
  file I/O in the frame loop; no repeating background rewrite churn while idle; persistence APIs free
  of `std::fs`/`PathBuf` for wasm32.
- **Memory invariants** (`docs/memory.md`): keep hot struct sizes locked (`El == 160 B`, `Node == 144 B`,
  `Visual == 32 B`, `CompactStyle == 48 B`, `RetainedSlot == 144 B`, `NodeCold <= 160 B`,
  `TextSpec == 112 B`, `TextCold <= 96 B`, `Instance == 128 B`, `GlyphQuad == 56 B`, `Tx <= 400 B`,
  `Inh <= 96 B`); rare fields in two-tier `Cold<*Rare>` boxes guarded by `get_mut_if_some()`; three-tier
  trim cadence (`TrimUnused` 30 s active, `GiveBackUnused` 10 s idle / 1 s low-mem, `GiveBackAll`);
  per-backend Metal/DX12/Vulkan rules; `Gauge::heap` + `Lease` for Rust-heap telemetry.
- **Rust style** (`docs/rust-best-practices.md`): delegate generic public builders to non-generic
  `*_inner`; erase chunk-buffered I/O sinks (`&mut dyn Read/Write`); outline slow/error paths with
  `#[cold] #[inline(never)]`; `Box::pin` large cold sub-futures; `#[track_caller]` on invariant
  helpers; box cold error/skewed variants; reuse capacity (`clone_from`, `mem::take`); `_else` lazy
  combinators; `split_once`/iterators; `sort_unstable*` on deterministic total-order keys;
  `x * x` over `powi(2)`; `[u8; 256]` LUTs over byte branch chains; strict provenance
  (`.addr()`, `with_addr`, `ptr::without_provenance*`, `&raw const`/`&raw mut`); typed `objc2` over raw
  `msg_send!`; Win32 `lParam` buffers raw.
- **Public repo hygiene:** everything pushed stays public. Before committing run
  `git diff --cached | rg -n '/Users/|/private/var/|\.ts\.net|ses_[A-Za-z0-9]{20}'` and keep out
  secrets/tokens, home/temp paths, machine names/tailnet hostnames (use `host.example.ts.net`),
  session/chat/Slack links, private-session quotes, teammates' names on plans/opinions, private
  repos/branches, internal guide citations, agent handoff notes/logs/benchmark dumps, and unlinked
  generated videos/strips.
- **Security:** report privately per `SECURITY.md`; don't open public issues for vulnerabilities.
- **PRs:** maintainers don't take pull requests — have an agent open an issue describing bug/idea.

## Recent direction (context as of 2026-12-21)

- Huge performance/codegen wave (300+ commits/day): outlining cold paths below 800 lines, erasing
  generics/de-monomorphizing, CSR/bitset/open-addressed-table data structures, scratch-buffer reuse,
  SWAR/ASCII fast paths, event-driven waits replacing polling (image wait, media, update, devtools,
  dialogs, speechd), PaintKeep subtree reuse across fades/exits/offscreen/spatial cull, build-time
  prebaked kit tokens/shader sentinels, parallel wasm-opt/brotli/update hashing, test-profile
  `opt-level = 0` for non-compute crates, W29 layout resize fast paths.
- Web: forwarding `spatial_nodes` into CPU-canvas `Scene::new` and `draw_gpu_over`, shifting spatial
  node clips for in-canvas windows (prerequisites for `SpatialNode` on wasm32); Android Gboard IME;
  Ctrl+F DOM mirror highlight alignment.
- Kit/text: markdown code wrapping with hanging indent at one width; RTL mixed Latin-first Arabic
  markdown blocks/tables; neutral-start grapheme clusters and Prepend shaping visibility; virtual-list
  probe rollback and focus-retry memo drops.
- Platform fixes: Win32 `STARTUPINFO` first show, external hide visibility, startup font fallback,
  layered tooltip glyphs, IME reconversion; macOS quit ordering/panic propagation, cursor rect; Wayland
  shared `wl_seat` and staged layer-surface geometry; DX12 WARP/routing fixes; media Foundation audio
  format changes.
- Use `git log --since="24 hours ago" --format='%h %ad %an %s' --date=format:'%m-%d %H:%M'` and
  `changelog/unreleased/` to see what's new; check `changelog/` for user-facing entries.

## Where to look when extending Rune

| Need | Look at |
| --- | --- |
| Public builder methods | `docs/api-index.md` (generated), `crates/rune-el/src/el/**`, `crates/rune-host/src/app/**` |
| Kit components & API | `docs/kit-api-index.md`, `crates/rune-kit-core/src/**`, `examples/kit-gallery` |
| Runtime/commit/paint | `crates/rune/src/runtime/**`, `crates/rune-runtime/src/**`, `crates/rune-runtime-paint/src/**` |
| Renderer/shaders | `crates/rune/src/render/**`, `crates/rune/src/shaders/**`, `crates/rune-gpu/**`, `crates/rune-paint/**` |
| Platform hosts | `crates/rune/src/window/**`, `crates/rune/src/platform/**`, `crates/rune/src/overlay/**`, `crates/rune-window/**` |
| Text/fonts | `crates/rune-text/**`, `crates/rune-font/**`, `crates/rune-text-raster/**` |
| Layout | `crates/rune-layout/src/**` |
| Memory invariants | `docs/memory.md` |
| Direction / milestones | `PLAN.md`, `research/` |
| Changelog | `changelog/unreleased/`, `CHANGELOG.md` |
| Examples to copy | `examples/README.md` -> `hello`, `todo`, `settings`, `react-port`, `kit-gallery`, `live-values`, `shapes`, `overlay`, `web-hello`, `web-split`, `video-player` |
