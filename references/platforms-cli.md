# Rune CLI, platforms, hot reload, and packaging

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Source of truth: `crates/rune-cli/README.md`, `WEB.md`, `ANDROID.md`, `IOS.md`, `ELECTRON.md`,
`crates/rune/README.md` ("Live Rust editing", "Windows, trays, overlays, and media").

## `rune` CLI (`crates/rune-cli`)

Install: `cargo install --git https://github.com/anomalyco/rune --rev <dev-rev> rune-cli`, or from a
local checkout `cargo install --path <RUNE_ROOT>/crates/rune-cli`.

- `rune new <name>` — scaffolds a working app pinned to an upstream `dev` rev (not unpushed/fork-only
  commits): matching `[patch.crates-io]`, `[features] hot = ["rune/hot"]`, `[profile.rune-hot]`,
  `rune.toml`, live-patchable `src/view.rs`, headless spring test, best-effort `Cargo.lock`
  (`--no-lockfile` skips). `--path <rune-dir>` targets a local checkout; `--rev <sha>` / `--git <url>`
  customize the pin; `--android` scaffolds a shared desktop + Android project.
- `rune dev` — development loop. On macOS/Linux with Dioxus CLI `0.7.10` (`dx`) installed and
  `[features] hot` present: guarded live function-body hot patching (AST contract guard embedded in
  `rune`, no external guard binary/Python/Bash) + automatic rebuild/relaunch on structural/state
  edits. `dx` TUI auto-enabled on a TTY (`--interactive[=<bool>]`, `--no-interactive`, `[dev] interactive`).
  When `dx` 0.7.10 is missing — or by default on Windows, where stock `dx` 0.7.10 has known patching
  bugs — falls back to native watch-and-restart `cargo run`. `--mode hot` requires `dx`; `--mode restart`
  forces restart. `RUNE_DX=/path/to/dx` or `RUNE_DX_UNPINNED=1` bypasses the exact version pin.
  Hot-patch builds default `CARGO_TARGET_DIR` to the workspace's `target/` (`--target-dir`,
  `RUNE_DEV_TARGET_DIR`).
- `rune check` — verifies Rune git URL, rev, `[patch.crates-io]` list, `Cargo.lock` alignment (plus
  optional `--wasm-bindgen-cli`), then runs `cargo check` (`--pins-only` skips the check). Reads
  `.rune-pin.json` beside the workspace manifest when `--rune-manifest` is omitted, so CI needs no
  network and doesn't depend on the CLI's own rev.
- `rune pins sync` — aligns every member's `anomalyco/rune` git dependency, Rune git entries in
  `[patch.*]`, and root `[patch.crates-io]` on one 40-char commit + canonical HTTPS URL; removes
  patches the new rev no longer needs; preserves app-owned patches; writes `.rune-pin.json`; refreshes
  `Cargo.lock` (`--no-lock` skips, `--dry-run` previews). Target rev: `--rev`, `--from-peer <workspace>`,
  `--rune-manifest` checkout, or upstream `dev`.
- `rune pins check` — alias for `rune check --pins-only`.
- `rune doctor` — inspects `rustc`, `cargo`, platform prerequisites (Windows GNU `dlltool`, Linux
  `libxkbcommon.so.0`/`libwayland-client.so.0` via `dlopen`), `dx` 0.7.10 status, project config/pins.
- `rune android build` / `rune android run` — cross-platform APK packager and device runner (Windows,
  macOS, Linux; no Bash/Python/zip needed). Defaults from `[package.metadata.rune.android]` /
  `rune.toml [android]`; resolves Rune's Kotlin host from the pinned `rune` dep via `cargo metadata`;
  compiles `res/` with `aapt2`, verifies `.so` exports/`DT_NEEDED`, strips `.so` (`--strip
  <none|debuginfo|symbols>`), universal APK by default or `--split-per-abi`, aligns with
  `zipalign -P 16 4`, signs with debug or release credentials. Uncompressed 16 KiB-aligned `.so` +
  `d8` default (fast mmap); opt into `--compress-native-libs`, `--minify` (R8), or `--compact`
  (both) for smaller downloads at install-time extraction cost.
- `rune bundle` — deterministic signed installable desktop packages: macOS (`.app`, `.app.zip`,
  `.dmg`), Windows (portable dir, `.zip`, `.msix`), Linux (FHS dir, `.tar.gz`, pure-Rust `.deb`,
  `.AppImage`); emits `<stem>.bundle.json` SHA-256 + BLAKE3 receipts. Reads
  `[package.metadata.rune.bundle]` / `rune.toml [bundle]` (rejects secret keys in TOML); supports
  `--bin-path`, `--scheme`, `--file-type`, `--resource`, `--usage`/`--mic`/`--camera`, `--dry-run`,
  `--json`; invokes native signing/notarization tools (`codesign`, `xcrun notarytool` + `stapler`,
  `hdiutil`, `makeappx`, `signtool`, `appimagetool`) from environment credentials.
- `rune check --a11y [--base <rev>]` — scans Rust view sources for accessibility issues
  (`unnamed-control`, `focus-role-mismatch`, `unnamed-image`, literal `label-in-name-mismatch`)
  without building; suppress intentional sites with `// rune-a11y-allow(<rule>): <reason>`.
- `rune preview` / `rune capture` / `rune replay` / `rune inspect` — offline story preview bundles,
  privacy-safe `.runecap` diagnostic bundles (`inspect`/`diff`/`save`/`view`), fixture replay
  validation, and live `--inspect-socket` control incl. stdio MCP (`inspect mcp`, `tree`, `a11y-audit`,
  `action`, `input`, `snap`, `wait`, `clock`, `call`).
- `rune split` / `rune strip-panics` — split an `--emit-relocs` wasm module into main/shared/cold
  chunks (`--out-dir`, `--instrument`, `--profile`, `--keep`, ...) and strip panic formatting/source
  paths from a named wasm module.
- `rune --list` — built-ins + installed external `rune-<name>` commands discovered on `PATH`,
  `$CARGO_HOME/bin`, `~/.cargo/bin`. External subcommands get verbatim args/stdio/exit code, recursion
  guard `RUNE_EXTERNAL_DEPTH` (cap 16), and env: `RUNE_CLI`, `RUNE_CLI_VERSION`, `RUNE_CLI_REV`,
  `RUNE_PINNED_REV`, `RUNE_WORKSPACE_ROOT`.

Config precedence: built-in defaults < `Cargo.toml` `[package.metadata.rune.*]` < `rune.toml` < env < CLI flags.

```toml
# rune.toml
[dev]
patch = ["src/view.rs", "src/ui/**/*.rs"]
features = []
bin = "my-app"
```

## Hot reload (`rune dev`, `hot` feature, `scripts/rune-dev`, `scripts/rune-hot`)

- **Hot-patches live:** function-body edits (free functions excluding `main`, inherent `impl` methods)
  and value-only `const` edits (not used in layout/type/discriminant, `const fn`, `static`, or startup
  contracts), preserving `AppSpec.init` state, scroll positions, active springs; `AppSpec.setup` and
  `OverlaySpec.setup` re-run through the patch table before the view recommits (guard one-time work
  on app state); panicking patched `setup`, `poll`, `on_key`, or `view` fall back to startup.
- **Requires restart:** signature, struct/type, `static`, layout-determining `const`, import,
  trait-impl, or dependency edits (`--local`/`scripts/rune-hot` rebuild + relaunch from
  `AppSpec.init` unless `App::dev_state(save, restore)` opts in).
- **Headless live loop:** `-- --snap-on-patch out.png --hot-control control.json` emits a fresh PNG +
  `.json` tree on every patch or atomic JSON command (`tap`, `scroll`, `pause`, `step`).
- Raw script path with `hot` feature: `scripts/rune-dev --local settings`,
  `scripts/rune-hot --manifest ../my-app/Cargo.toml --patch 'src/ui/**/*.rs'`.

## Web (`wasm32`)

- Repo helper: `scripts/web-build.sh <example> [--split] [--no-html]` (parallel `wasm-opt` across
  split chunks; `--watch` excludes custom Cargo target dir). Match `wasm-bindgen-cli` to the locked
  `wasm-bindgen` version.
- Browser entry point: wasm-bindgen app mounting on a page canvas; `rune::web::open_url`,
  `register_json_island` / `mount_rune_island` (React-hosted Rune panels with JSON props in,
  bubbling `CustomEvent`s out, StrictMode-safe), `App::on_frame_drawn`.
- Mobile web: safe-area insets via `cx.safe_area()`, `Cx::keyboard_inset()` / `keyboard_shift`,
  Android Gboard IME bridge, mirrored DOM a11y tree + Ctrl+F highlight alignment.
- **Fonts:** web has no system font discovery. Bundle fonts in `AppSpec.fonts` or draw icons as
  vector `Shape`/bundled SVG; symbol glyphs (`⌘`, `✕`, `▸`, `↻`) otherwise show tofu.
- `jspi` feature (default) enables JS Promise Integration task fibers (`rune::task::start_runners/wait/
  sleep`); without it `spawn_local`-style task work runs in 8 ms timer slices. Automatically compiled
  out under `target_feature = "atomics"`. Apps that use `spawn_local` without JSPI must account for
  the default `jspi` feature (see `crates/rune/README.md` / `WEB.md`).
- `--html out.html` / `Runtime::snapshot_static_html` export static HTML/CSS first frames
  (`static-html-snapshot` feature, implied by `headless`).
- Spatial nodes on wasm32: in-canvas window spatial clip shifting + `draw_gpu_over` forwarding
  (`#10651`, `#10592`) are landing to enable `SpatialNode` on web; check `WEB.md` for current state.
- Code splitting: `#[rune::split]`, `SplitSlot`, `LazyView`, `SplitError`, `rune_headless::split`
  (see `examples/web-split`).

## Android (`ANDROID.md`)

- `rune new my-app --android` generates `src/app.rs`, `src/lib.rs` with `rune::android_main!(app::start)`,
  `cdylib` + `rlib`, safe-area/keyboard padding, `AndroidManifest.xml`.
- `rune android build` / `rune android run` (or repo scripts `scripts/android-run.sh`, which respects
  `CARGO_TARGET_DIR`).
- Kotlin host `RuneActivity`/`RuneView` (`SurfaceView` + `Choreographer`) drives `LayerHost` over
  `ANativeWindow` via JNI; IME via `InputConnection`, a11y via `AccessibilityNodeProvider`/TalkBack,
  haptics via `UIFeedbackGenerator`-equivalent, notifications via `rune-notify` (`NotificationManager`).
- Vulkan command-buffer submit/present runs on a worker thread on Android.
- `pay` feature (default-off): `Tx::pay` drives Google Pay reflectively via
  `com.google.android.gms:play-services-wallet` (or a custom `RuneView.onPayment`), no bundled Play
  Services AARs; `Tx::open_auth*` launches Chrome Custom Tabs.

## iOS (`IOS.md`)

- Standalone (`UIApplicationMain`) or embedded UIKit/SwiftUI `RuneView` shell driving `LayerHost` over
  `CAMetalLayer` with `CADisplayLink` target-timestamp pacing, `UITextInput` + selection handles/edit
  menu, VoiceOver (`UIAccessibilityElement`), `UIPasteboard`, `UIFeedbackGenerator` haptics.
- Repo scripts: `scripts/ios-app` (resolves package version via `cargo metadata`, honors custom
  Info.plist `CFBundleIdentifier`), `scripts/ios-lib` (staticlib target name via `cargo metadata`).
- Apple Simulator: sampled textures use private storage mode (`#10608`); native Metal ships
  precompiled `.metallib` (refresh with `scripts/precompile-metal-shaders.sh` after WGSL edits).
- `pay` feature (default-off): links `PassKit.framework` and presents `PKPaymentAuthorizationController`;
  `Tx::open_auth*` uses `ASWebAuthenticationSession`; `Tx::open_in_app_browser` uses `SFSafariViewController`.

## Desktop OS integration

- **Multi-window & lifetime:** `App::window`, `rune::open_window`, `rune::run_windows`;
  `App::shared_window` / `Tx::open_shared_window` / `AppHandle::open_shared_window(SharedWindowSpec<S>)`
  for secondary windows over shared state `S` with automatic cross-window dirty/wake sync
  (`SharedWindowSpec::keep_app_alive` keeps the app and peer windows alive when the primary closes);
  `App::keep_running` / `windowless` for tray/background apps; `rune::single_instance`;
  `App::on_open_url` (deep links), `App::on_open_files` (document opens).
- **Menus/tray/dialogs:** native menu bars (`App::menu_item(MenuItem<S>)`, `App::standard_menus()`, `MenuItem::{about, submenu, with_action}`),
  pop-up/context menus (`Tx::popup_menu`), tray (`rune::Tray::new(TraySpec::new(id, title, icon).menu(..), |TrayEvent| ..)`,
  installed from `App::on_ready`: macOS `NSStatusItem`, Windows notification icon, Linux
  StatusNotifierItem), global shortcuts (`App::global_shortcut`, `App::global_shortcut_hold`, `App::global_double_press`),
  native file dialogs (`native-file-dialog`), `MessageDialog`, OS file drops (`El::on_drop_files`,
  `App::on_file_drag`), outbound drags (`El::drag_out`), launch-at-login (`rune::set_login_item`),
  Spotlight (`rune::spotlight_index`), credentials (`rune::credentials`), haptics (`Tx::haptic`),
  notifications (`rune_notify::post`).
- **Overlays & panels:** `App::overlay(OverlaySpec<T>, state)` → non-activating always-on-top surfaces
  (macOS `NSPanel`, Wayland `wlr-layer-shell` with XWayland fallback, X11 override-redirect, Windows
  `WS_EX_NOACTIVATE` tool windows); update from any thread via `OverlayHandle`.
- **Embedded hosts:** `LayerHost<S>` (`platform::embed`) renders directly into a caller-supplied Apple
  `CAMetalLayer`, Android `ANativeWindow`, or desktop window handle (`LayerHost::from_window_handle`).
- **System materials:** `El::system_material` / `El::system_material_with(SystemMaterial, MaterialParams)` /
  `App::window_backdrop(WindowBackdrop::{Mica, MicaAlt, Acrylic, Blur})`; macOS `NSGlassEffectView`
  (macOS 26+) or `NSVisualEffectView` synced via Core Animation transactions, `SystemMaterial::Backdrop`
  (macOS `CABackdropLayer` + `CAFilter` when built with `macos-backdrop`); Windows 11 Acrylic requires
  `windows-system-material`; Wayland blur needs translucent/transparent fill. Full design guide:
  `references/liquid-glass.md`.
- **GPU/CPU startup:** `CpuFirst::Auto` paints frame 1 on `CpuPainter` on Windows/Linux/full-window web
  and hands over to GPU in background; stays on CPU at idle when only software adapters (WARP,
  lavapipe) exist; override with `RUNE_CPU_FIRST` / `App::cpu_first(CpuFirst::Off)`.
  `App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR | ..)` compiles optional effect pipelines in
  background; `App::prewarm_shaders` does the same for shader variants; `App::capture_crashes` /
  `App::on_crash` collect crash diagnostics; `App::on_screenshot` / `App::on_shake` expose the
  corresponding host events; `App::windowless_at_login` starts hidden at login.
- **Linux Wayland:** layer surfaces share one `wl_seat` and bind window seat devices lazily; layer
  surface geometry/viewport staged until buffer commit (recent fixes); windows and layer-shell bind
  `zwp_tablet_manager_v2` so stylus proximity/motion/tip/barrel buttons/wheel arrive as pointer input.
- **macOS:** `MacWindowOptions` (color space, `accepts_first_mouse(false)`, `launcher_panel`,
  `title_from_file`, `show_title`), `Tx::set_represented_file`, `Tx::set_document_edited`,
  `App::on_close_request` / `on_quit_request` (`CloseResponse`/`QuitResponse`), `color_scheme`,
  `Tx::toggle_maximized`/`set_full_screen`.

## Packaging & distribution

`rune bundle` (see above); `scripts/mac-app` + `rune-mac` swaps rebuilt macOS bundles in place;
strip `__COMPAT_LAYER` (`Command::env_remove("__COMPAT_LAYER")`) when launching a Windows app from a
`*-setup.exe` installer so `apphelp.dll` shims don't slow `main`. For migration from Electron see
`ELECTRON.md` and `examples/electron-port`; from React see `REACT.md` and `examples/react-port`.
