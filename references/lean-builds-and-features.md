# Lean builds, feature trimming, and memory budget

> Rune is built as composable Cargo features: nearly everything is a feature-gated subsystem, and
> with `default-features = false` most public APIs stay compiling as thin stubs so an app can drop
> code (and its binary size, RAM, startup work) without `#[cfg]` in its own source. Use this guide
> when cutting memory/binary size or shipping a focused app.
>
> **Source of truth:** `<RUNE_ROOT>/crates/rune/README.md` → "Lean builds (`default-features =
> false`)" (a per-feature table of what turns into a stub), `<RUNE_ROOT>/crates/rune/Cargo.toml`
> (every feature's exact definition and comments), `crates/rune-kit/Cargo.toml` and
> `crates/rune-kit-core/Cargo.toml` (kit features), and the lean examples `examples/hello-400k`,
> `examples/hello-floor`, `examples/launch-floor`. Re-check the table against the current commit;
> feature names and defaults move fast.

## 1. How the `rune` feature graph works

- `default` is the full stack: `full-runtime`, `desktop-shell`, `devtools`, `headless`, `cpu-boot`,
  `text-full`, `embedded-fonts`, `aat`, `autohint`, `retained-paint`, `retained-region`,
  `eager-scroll-cull`, `partial-damage`, `virtual-list`, `layer-effects`, `uber-shaders`,
  `accessibility`/`a11y-tree`, `desktop-shell`, platform backends (`metal-backend`,
  `dx12-backend`, `x11`, `wayland-*`, `web-browser`, ...), image codecs (`png`, `jpeg`, `gif`,
  `webp`, `bmp`, `ico`, `svg`, `svg-raster`, `pdf-preview`, ...), media (`media`, `audio-decode`,
  `macos-media`, `windows-media`), `json`, `jspi`, `spellcheck`/`hunspell`, `editing` features
  (`text-edit`, `text-selection`), and more. Check `crates/rune/Cargo.toml` for the exact current
  list before trimming.
- With `default-features = false`, **you must opt into one runtime graph**:
  - `full-runtime` — the full multi-window runtime (`app`, `runtime`, `render`, `window`, `overlay`,
    `input`, `frame`). Every "full-runtime feature" also implies it; lean full-runtime callers
    must add it explicitly.
  - `flat-core` — minimal single-window runtime for tiny apps (implies `text-system-core`, layout
    and motion). Inert if `full-runtime` is also enabled (feature unification).
  - Bare `default-features = false` with neither omits the runtime graph entirely.
- **Stubbed APIs warn once and draw/behave flat** instead of failing to compile. Know the key
  trade-offs (full table in `crates/rune/README.md`):
  - `layer-effects` off → offscreen-layer passes are no-ops: `El::backdrop_blur`, `El::blur`,
    `El::motion_blur`, `El::drop_shadow`, `El::render_effect`, masks (`El::mask_linear`,
    `El::mask_fade_x/y`), cutouts, `El::blend_mode`, `El::layer_isolated` and most transforms draw
    flat/untransformed (warn once). **Keep `layer-effects` for any Liquid Glass / blur UI.**
  - `desktop-shell` off → tray, native/popup menus, global shortcuts, **system backdrop materials**
    (`El::system_material`), printing, login items, message dialogs, Spotlight, out-of-window
    popups compile as no-op stubs. It also implies `uber-shaders`, `css-grid`, `terminal-grid`,
    `app-drag`, `animated-icons`, `memory-inspect`. Keep it for native-feeling desktop chrome or
    native materials (`SystemMaterial::{Glass, Popover, Sidebar}`).
  - `uber-shaders` off → `Renderer` boots in flat-core mode (rects + compact glyphs only);
    `Kind::Shadow` becomes a feathered rect and non-flat primitives (canvas shapes) are skipped.
  - `virtual-list` off → `El::virtual_rows*` / `virtual_cols*` / `virtual_grid*` / `virtual_items`
    build no rows/items and warn once; `El::virtualize` mounts every row.
  - `retained-paint` off → no `PaintKeep` reuse; every changed frame does a full flat paint build.
  - `partial-damage` off → every presented frame redraws the whole swap-chain surface.
  - `cpu-boot` off → no software `CpuPainter` first frame/GPU-less fallback; windows open directly
    on the GPU (fine for lean GPU-first apps; omit ~0.35 MiB release code).
  - `text-edit` / `text-selection` off → `TextEdit`, undo, IME composition compile as minimal
    stubs / selection is a no-op. Keep them for any editable UI.
  - `accessibility` / `a11y-tree` off → OS screen-reader bridges omitted / tree actions stubbed.
  - `pay` off (default) → `Tx::pay` / `rune::pay::{available, available_for}` are unavailable
    (returns `false`); enable `pay` for token-only iOS PassKit / Android Play Services payment sheets.
  - `headless` / `devtools` / `tooling` off → snapshots/HTML export/playground/headless CLI flags
    become stubs. **Release builds that need `--snap/--tree/--script` must enable `tooling`.**
  - `dx12-backend` off on Windows → no native DX12 GPU rendering; enable `dx12-backend` or
    `direct-dx12`. `metal-backend` off on Apple → enable `metal-backend` or `direct-metal`.
  - `layer-effects`/`uber-shaders`/`headless`/`desktop-shell` are heavy; `devtools` pulls
    `headless` + `json`; `hot` pulls `devtools`; `keys-overlay` adds ~1.46 MB of exe and extra
    generic codegen on every build.

## 2. Recipes

### A. Normal desktop/web app (keep ergonomics, trim at the edges)

Start from defaults, then opt out only the costs you don't need:

```toml
[dependencies]
# portable feature set (trim further per app needs)
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = [
    "full-runtime", "desktop-shell", "text-full", "embedded-fonts",
    "retained-paint", "partial-damage", "virtual-list", "layer-effects", "uber-shaders",
    "text-edit", "text-selection", "accessibility", "a11y-tree", "json", "css-grid",
    "png", "jpeg", "webp", "svg", "svg-raster",
] }

# platform backends/window features per target (same git URL + rev)
[target.'cfg(target_os = "windows")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["dx12-backend"] }
[target.'cfg(target_os = "macos")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["metal-backend"] }
[target.'cfg(target_os = "linux")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["x11", "wayland-csd-frame", "wayland-csd-title", "kde-blur"] }
```

Drop `desktop-shell` only when you draw your own window chrome and don't use native menus/tray/
system materials; drop `layer-effects` only if you don't use blur/shadows/masks/rotations/glass;
drop `text-edit`/`text-selection` only if the UI has no editable or selectable text.
For release headless snapshots add `"tooling"` (it pulls `devtools`/`headless`).

### B. Minimal lean single-window app (like `examples/hello-400k`)

`examples/hello-400k` is the canonical lean app: `default-features = false`, `text-system-core`
(OS-native shaper, no full text stack), per-target direct backend + `flat-core`:

```toml
[dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["text-system-core"] }

[target.'cfg(target_os = "linux")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["direct-vulkan", "flat-core"] }

[target.'cfg(target_os = "windows")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["direct-dx12", "flat-core"] }

[target.'cfg(target_os = "macos")'.dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["direct-metal", "flat-core"] }
```

Constraints of this profile: flat-core renderer (`uber-shaders` off: no canvas/shadow primitives),
no CSS Grid, no virtual lists, no accessibility tree, no desktop shell, no `core::fmt`.
`direct-dx12` / `direct-metal` / `direct-vulkan` select the first-party direct GPU backends.
Build with the lean profile (below): `./scripts/build-release-lean.sh -p hello-400k`.

### C. UI without effects (low-RAM kiosk/HUD)

Skip `layer-effects`, `uber-shaders`, `desktop-shell`, `cpu-boot`, `retained-paint`,
`partial-damage`, `virtual-list`, `accessibility`, codecs/media; keep `full-runtime` (or
`flat-core`), a text engine, a GPU backend and `text-edit`/`text-selection` only if inputs exist.
Expect flat rendering (no blur/shadows/masks/rotations) — acceptable for simple flat UIs only.

### D. Runtime memory trimming (no recompilation)

- **Image textures:** `App::image_gpu_budget(Some(GpuBudget { resident, volatile }))` (also
  `ImageCache::set_gpu_budget(..)`) caps resident/volatile GPU texture bytes; default bounded
  caches evict on idle. Bound decoded pixel caches in entries *and* bytes.
- **Release GPU when hidden/minimized/closed:** `App::release_gpu_when_minimized(Duration)`,
  `App::release_gpu_when_closed()`, and macOS `App::release_surface_when_hidden(Duration)`.
- **Blur budget:** `App::blur_policy(BlurPolicy::Auto)` disables blur passes on CPU/software/GL
  tiers and under OS Reduce Transparency; keep blur areas scoped to chrome, not full-window.
  `App::backdrop_blur_batching(BackdropBlurBatching::ElementBounds)` lets adjacent glass controls
  share one backdrop pass split.
- **Native material cap:** `App::max_native_materials(n)` (default 4, max 64) — lower it to bound
  native material views.
- **Idle:** idle windows must draw nothing; stop animation/poll loops when settled; backdrop copy +
  blur pyramid and spare caches are released at rest and lazily recreated.
- **Startup vs memory:** `App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR)` /
  `App::prewarm_shaders` / `rune::prewarm_gpu()` trade startup work for first-frame smoothness;
  they don't reduce steady-state memory. Omit prewarm in tight-memory builds.
- **GPU memory policy:** `App::gpu_memory_policy(GpuMemoryPolicy::{MemoryUsage | Performance |
  Manual { block_size }})` is a suballocation hint; its docs note it currently has no effect on
  backend allocators, so don't rely on it as the main lever.

## 3. `rune-kit` / `rune-kit-core` trimming

`rune-kit` defaults to `["syntax", "studio"]` (`studio` = umbrella of every authoring widget).
`rune-kit-core` defaults to `["syntax"]` only. For lean apps:

```toml
rune-kit = { git = "https://github.com/anomalyco/rune", rev = "<sha>", default-features = false, features = ["markdown", "table"] }
# rune-kit-core supports the same names directly if you don't need the compatibility facade.
```

| Feature | Adds |
| --- | --- |
| `syntax` | Built-in syntax highlighting via `rune-highlights` (~190 languages; perf/allocation cost) |
| `markdown` | `Markdown` + `MarkdownStyle` (plain code fences unless `syntax` is also on) |
| `mermaid` / `math` | Mermaid fence rendering (`rune-mermaid`) / sandboxed LaTeX math (wasmi + wasm, background worker) — both imply `markdown` |
| `subtitles` | `SubtitleOverlay` for `rune::SubtitleCue` (OPT-IN, not in `studio`; pulls in media) |
| `studio` | Bundle: `ansi-log`, `chart`, `code-editor`, `extra-widgets`, `media-viewer`, `menu`, `node-graph`, `number-pad`, `shell-layout`, `sortable`, `swipe-row`, `table`, `timeline`, `wheel-picker`, `zoom-pan` |
| `ansi-log`, `chart`, `code-editor`, `extra-widgets`, `media-viewer`, `menu`, `node-graph`, `number-pad`, `shell-layout`, `sortable`, `swipe-row`, `table`, `timeline`, `wheel-picker`, `zoom-pan` | Individual studio component families (dependencies: `media-viewer`→`timeline`+`zoom-pan`; `swipe-row`→`menu`; `timeline`→`zoom-pan`; `node-graph`→`zoom-pan`+`rune-headless/node-graph`) |
| `serde`, `frame-profile` | Optional serialization of headless state (`DockLayout`); phase timings for benches |

Note: `Markdown::selectable(true)`/copy features also need `El::selectable` support from `rune`'s
`text-selection` (part of default; off under `default-features = false` unless enabled).

## 4. Build profiles and the lean toolchain

- `[profile.release]` in the root workspace is the normal optimized build (symbols stripped,
  incremental off). Benchmarks use `--profile perf` (keeps symbols). `[profile.release-lean]`
  (`opt-level = "z"`, fat LTO, `codegen-units = 1`, `panic = "abort"`, `strip = "symbols"`) is the
  size-oriented profile.
- `scripts/build-release-lean.sh -p <example>` builds with `release-lean` plus platform linker
  size flags (unwind tables, `--gc-sections`/`--icf=all`, `.eh_frame` trimming where safe) and
  prints exact stripped binary bytes/KiB. `--build-std` (nightly + `rust-src`) rebuilds `std` with
  `optimize_for_size` and `panic=immediate-abort`; `--keep-eh-frame` keeps unwind tables.
- Size vs speed: `opt-level = "z"` + fat LTO + single codegen unit can slow hot paths and lengthen
  clean builds. Measure startup/frame time before choosing `release-lean`; use normal `release`
  for performance-sensitive apps.
- Reference numbers live in the examples' READMEs: `hello-400k` (lean exe target),
  `hello-floor` (minimum window memory ladder, `measure.ps1` on Windows), `launch-floor` (minimum
  first-frame launch cost, `LAUNCH_FLOOR=warm`, `LAUNCH_FLOOR_MEMORY_POLICY`,
  `LAUNCH_FLOOR_CPU_FIRST`). Use them as baselines instead of guessing.

## 5. Pitfalls checklist

- [ ] With `default-features = false`, did you enable `full-runtime` **or** `flat-core`, a text
      engine (`text-full` / `text-system` / `text-system-core`), and a backend for every target
      (`dx12-backend`/`direct-dx12`, `metal-backend`/`direct-metal`, `direct-vulkan`)?
- [ ] Any blur, shadow, mask, rotation, blend-mode, Glass lens or `El::backdrop_blur` in the UI ⇒
      keep `layer-effects` (and `uber-shaders`); system materials/native menus/tray ⇒ keep
      `desktop-shell`; Windows 11 Acrylic ⇒ `windows-system-material`; macOS tunable backdrop ⇒
      `macos-backdrop` (private API, App Store review risk; falls back to `Popover` when off).
- [ ] Virtual lists ⇒ `virtual-list`; editable/selectable text ⇒ `text-edit`/`text-selection`;
      CSS Grid ⇒ `css-grid`; OS screen readers ⇒ `accessibility` (+ `a11y-tree`).
- [ ] Release builds that need `--snap`/`--tree`/`--script`/`--trace` include `tooling`; skip
      `keys-overlay` (~1.46 MB) unless you need key/pointer screencast overlays.
- [ ] Feature unification: one workspace member (or dev-dependency) enabling default features
      re-enables them for everyone. Audit with `cargo tree -e features -p <app>` (inverse:
      `cargo tree -e features -i rune`).
- [ ] Stubbed features warn once on stderr (or browser console) and render flat/empty — check the
      run log after trimming; a silently empty list or missing shadow is usually a trimmed feature.
- [ ] Trimmed the kit too: `rune-kit` `default-features = false` with only the component features
      used; `Markdown` requires `markdown` (not in defaults); `syntax` only if code highlighting
      is needed.
- [ ] Memory knobs applied: GPU image budget, release-GPU-on-close/minimize, blur policy,
      material cap, idle stops drawing; verified with the `hello-floor`/`launch-floor` style
      measurement rather than assumptions.
