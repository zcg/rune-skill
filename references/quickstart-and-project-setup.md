# Rune: project setup, dependencies, and features

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Source of truth: `<RUNE_ROOT>/crates/rune/README.md` ("Depending on Rune", "Bumping Rune",
"Linux system packages"), `crates\rune-cli\README.md`, `Cargo.toml` in the rune checkout.

## Dependency shapes

### Git pin (recommended, supported way to consume Rune)

```toml
[dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<40-char dev sha>" }
```

- Pin a `dev` revision. `dev` is fast-forward-only (never force-pushed/rewritten) so pins stay buildable.
- Rune ships **zero vendored crates** and needs no `[patch.crates-io]` entries in downstream workspaces.
- Every Rune dependency and `[patch.crates-io]` entry in one workspace must share the **same URL and
  same `rev`**, otherwise Cargo builds two copies or skips patches (`Patch ... was not used in the crate graph`).
- Companion crates live in the same repo, so they take the same `git` + `rev`:
  - `rune-kit` (`crates/rune-kit`) — re-export facade over `rune-kit-core`, default features `syntax` + `studio`
  - `rune-kit-core`, `rune-headless`, `rune-theme-opencode` (`themes/opencode`), `rune-mermaid`,
    `rune-fx`, `rune-light`, `rune-notify`, `rune-register`, `rune-knobs`, `rune-perf-monitor`,
    `rune-cli` (`rune` binary)
  - crates.io dev snapshots exist under `rune-ui` (lib name `rune`) + `rune-ui-*` names, but git pin is the
    supported path; if using crates.io pin `=0.0.0-dev.N` exactly.

### Local path (during development against `<RUNE_ROOT>`)

```toml
[dependencies]
rune = { path = "<RUNE_ROOT>/crates/rune" }
# or let the CLI generate it:
# rune new my-app --path <RUNE_ROOT>
```

`rune new --path <rune-dir>` writes a `path` dependency and matching patch lines for that checkout.

### Mirror / offline

Cargo treats each `(git URL, rev)` pair as a separate source. Pick one strategy and apply it to every
Rune line:

1. **Git URL rewrite (recommended):** keep `https://github.com/anomalyco/rune` in `Cargo.toml`,
   set `[net] git-fetch-with-cli = true` in `.cargo/config.toml`, and on restricted runners run
   `git config --global url."<mirror>".insteadOf "https://github.com/anomalyco/rune"`. `Cargo.lock`
   stays identical across machines.
2. **Mirror URL in manifests:** rewrite every Rune dependency and patch line together (lockfile records the mirror URL).
3. **Vendoring:** `cargo vendor` where source is reachable, commit the generated `[source]` config.
4. **Offline CI without vendoring:** warm a stable `CARGO_HOME` once with `cargo fetch`, then build
   with `--offline` or `--frozen`.

### Bumping Rune

1. Read `git -C <RUNE_ROOT> show <rev>:Cargo.toml` and align `rev` + `[patch.crates-io]` list.
2. `cargo check` and verify zero `Patch ... was not used` warnings. If Cargo says a patch was unused
   because a newer compatible point release exists, pin it: `cargo update -p <crate> --precise <version>`.
3. On web, match `wasm-bindgen-cli` to the locked `wasm-bindgen` version (see `WEB.md`).
4. Verify pins in CI with `scripts/check_rune_pins.py`:
   ```sh
   git -C path/to/rune show <rev>:Cargo.toml > rune-Cargo.toml
   python3 check_rune_pins.py --rune-manifest rune-Cargo.toml
   ```
   Or use `rune check` / `rune pins check` / `rune pins sync` (see `platforms-cli.md`).

## Prerequisites

- **Rust:** edition 2024 workspace; check `<RUNE_ROOT>/rust-toolchain.toml` for the pinned toolchain.
- **Windows:** MSVC toolchain (`x86_64-pc-windows-msvc`, rustup default) needs only the Visual Studio
  C++ build tools rustup asks for. The GNU toolchain also needs MinGW-w64 binutils on `PATH`
  (`windows-link` + `raw-dylib` need `dlltool`; rustup's `rust-mingw` copy lacks `as`). Install MSYS2
  `mingw-w64-ucrt-x86_64-binutils` and put `C:\msys64\ucrt64\bin` on `PATH`, or set
  `RUSTFLAGS=-Cdlltool=C:\msys64\ucrt64\bin\dlltool.exe`.
- **Linux runtime libs:** `libxkbcommon.so.0` and `libwayland-client.so.0` are `dlopen`ed at runtime
  (no link-time `-l` needed):
  - Debian/Ubuntu: `apt-get install libxkbcommon0 libwayland-client0` (+ `libxkbcommon-x11-0`,
    `mesa-vulkan-drivers` for X11/Xvfb or software Vulkan)
  - Fedora: `dnf install libxkbcommon wayland-client`; Arch: `pacman -S libxkbcommon wayland`
  - musl targets default to `+crt-static`, where stub `dlopen` cannot load them; windowed musl apps
    need `RUSTFLAGS="-C target-feature=-crt-static"`.
- **Headless `--snap`:** needs no display server. Visible windows fall back to `CpuPainter` when no
  Vulkan driver is present unless `CpuFirst::Off` or `WGPU_ADAPTER_NAME` is set.

## What `rune new` generates

- `Cargo.toml`:
  - `edition = "2024"`, `[features] hot = ["rune/hot"]`
  - `rune = { git = ..., rev = ... }` or `{ path = ... }`, plus matching `[patch.crates-io]` if the
    pinned rev needs them
  - `[profile.rune-hot]` inheriting `dev` (`debug = 0`, `incremental = true`, png/fdeflate opt-level 3)
  - `--android` adds `[lib] crate-type = ["cdylib", "rlib"]`, `src/app.rs`, `src/lib.rs` with
    `rune::android_main!(app::start)`, `AndroidManifest.xml`, safe-area/keyboard padding
- `rune.toml`:
  ```toml
  [dev]
  patch = ["src/view.rs", "src/ui/**/*.rs"]
  features = []
  bin = "my-app"
  ```
- `src/main.rs`: `State`, `rune::run(AppSpec { scenes, ..AppSpec::new(...) })`, plus a headless
  `#[cfg(test)]` spring test using `Runtime::new(...)`, `rt.frame`, `rt.find`, `rt.pointer_down/up`,
  `rt.presented("knob")`.
- `src/view.rs`: `pub fn view(s: &State, cx: &mut Cx<State>) -> El` (function-body edits here hot-patch
  under `rune dev`).

## Feature flags on the `rune` crate (summary)

`default` enables the full stack (`a11y-tree`, `accessibility`, `animated`/`animated-icons`,
`app-drag`, `cpu-boot`, `css-grid`, `desktop-shell`, `devtools`, `dx12-backend`, `eager-scroll-cull`,
`embedded-fonts`, `full-runtime`, `headless`, `icons`, `json`, `jspi`, `layer-effects`,
`macos-media`/`macos-standard-menus`, `media`, `metal-backend`, `partial-damage`, `pdf-preview`,
image codecs (`png`/`jpeg`/`gif`/`webp`/`bmp`/`ico`/`svg`/`svg-raster`), `retained-paint`,
`retained-region`, `spellcheck`/`hunspell`, `terminal-grid`, `text-edit`/`text-selection`,
`text-full`, `uber-shaders`, `virtual-list`, `windows-media`, `wayland-*`, `web-browser`/`web-video`,
`x11`, ...). Most apps just use default features.

Lean / opt-in features worth knowing (full comments in `crates/rune/Cargo.toml`):

| Feature | Effect |
| --- | --- |
| `tooling` | Headless CLI flags (`--snap`, `--tree`, `--script`, `--trace`, `--strip`, `--video`, `--html`, ...) in **release/perf** builds. Debug builds include tooling when `devtools` (default) is on. |
| `headless` | Pre-rasterization frame snapshots, headless stepper, static HTML snapshot; implied by `devtools`/`tooling` |
| `devtools` | Playground, rewind, motion gate, story preview; default on |
| `hot` | Live function-body hot patching (Dioxus `dx` 0.7.10 / `subsecond`); enables `devtools` |
| `json` | First-party `rune-json` (`Theme::from_json`, `Runtime::accessibility_json`, etc.); on by default |
| `full-runtime` | Full app/runtime/render/window/overlay graph; required for normal apps when `default-features = false` |
| `flat-core` | Minimal single-window runtime for tiny apps; inert when `full-runtime` is also unified |
| `text-full` / `text-system` / `text-system-core` | Full deterministic text stack (default) vs lean OS-native shaper (DirectWrite/CoreText/Fontconfig+FreeType) |
| `embedded-fonts` / `embedded-sans` / `embedded-mono` | Bundle Inter (+ IBM Plex Mono on web) as fallback fonts |
| `cpu-boot` | Software CPU first-frame/fallback rasterizer; default on (omit for lean GPU-first builds) |
| `retained-paint`, `partial-damage` | PaintKeep reuse and partial-damage diffing; default on, omit for lean builds |
| `accessibility` | Native a11y bridges (default on) |
| `desktop-shell` | Menus, tray, dialogs, shortcuts, file dialogs, etc. (default on; no-op stubs when off) |
| `native-file-dialog` | Native Open/Save/folder dialogs (also needs `dbus` on Linux) |
| `keys-overlay` | `--keys`/`--pointer` screencast overlays (adds a second runtime + ~1.46 MB; opt-in) |
| `jspi` | Web JS Promise Integration fibers (`rune::task::start_runners/wait/sleep`); default on, auto-disabled under atomics |
| `web-browser`, `web-video` | Web host support / web video; default on |
| `wayland-csd-frame`, `wayland-csd-title`, `x11` | Linux window decoration/CSD and X11; default on |
| `windows-system-material`, `macos-standard-menus`, `macos-media`, `windows-media` | Platform-specific extras; default on where applicable |
| `frame-profile` | Phase clocks + `RUNE_FRAME_LOG` without implying tooling |
| `alloc-sites` | Heap dumps include GPU allocations (measurement builds) |
| `retained-region` | Isolated `RetainedRegion` subtree splicing; default on, omit for lean builds |
| `eager-scroll-cull` | Offscreen-row deferred layout/shaping in eager scroll lists; default on |
| `layer-effects`, `uber-shaders` | GPU layer effects and shared uber-shader pipeline (default on) |
| `direct-metal`, `direct-dx12`, `direct-vulkan`, `macos-backdrop` | First-party direct GPU backends / macOS tunable backdrop (`SystemMaterial::Backdrop`) |
| `kde-blur`, `wayland-hdr10` | Wayland KDE blur fallback / HDR10 surfaces |
| `terminal-grid`, `text-edit`, `text-selection`, `virtual-list`, `app-drag`, `css-grid` | Feature areas split out of the old core (default on) |
| `svg`, `svg-raster`, `svg-text`, `pdf-preview`, `avif`, `jxl`, `exr`, `heif`, `webm` | Vector/image/media format support (opt out individually for lean builds) |
| `animated`, `animated-icons`, `icons`, `icc`, `a11y-tree` | Animated app icons, icon sets, ICC colour, accessibility tree export |
| `media`, `audio-decode`, `native-surface`, `macos-media`, `windows-media`, `web-video` | Video/audio surface and backend features |
| `speech`, `spellcheck`, `hunspell`, `split` | Speech, spellcheck backends, wasm split macro (check `crates/rune/Cargo.toml` for the full current list) |

Example lean app (`examples/hello-400k`): `default-features = false` + `text-system-core` + a
per-target direct GPU backend (`direct-dx12`/`direct-metal`/`direct-vulkan`) + `flat-core`, no
`core::fmt`/`headless`; build with `scripts/build-release-lean.sh -p hello-400k`.

Example release app with headless flags: add `features = ["tooling"]` (or `["hot"]`, which implies
devtools/tooling chain).

For full trimming guidance (what each feature costs, which APIs become stubs, `rune-kit` feature
selection, lean build profile and runtime memory knobs) see [`lean-builds-and-features.md`](lean-builds-and-features.md).
