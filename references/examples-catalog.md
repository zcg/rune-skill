# Rune examples catalog (compiled, runnable references)

> **Examples are the most reliable reference when prose docs lag the code.** They are workspace
> members built and tested in CI, so their source compiles against the current `dev`. When unsure
> how to build something, find the closest example, read its `src/`, run it headlessly, then adapt.
> Docs can be stale: if `examples/README.md` disagrees with an example's `Cargo.toml` / `src/`,
> trust the source. Repo root: `<RUNE_ROOT>`.

All commands below run from the repo root (`<RUNE_ROOT>`). Headless flags (`--snap`, `--tree`,
`--script`, `--strip`, `--video`, `--trace`, `--scene`) work on every `rune::run` / `App::run` /
`rune::run_windows` binary in debug builds; see `headless-and-testing.md`.

## Quick map: need -> copy from

| Need | Start from | Source to read |
| --- | --- | --- |
| Minimal app, state, switch, spring, headless test | `examples/hello` | `src/main.rs` (includes `#[cfg(test)]`) |
| Keyed list, add/remove, enter/exit transitions, progress bar | `examples/todo` | `src/main.rs` |
| Settings window, sliders/toggles/segmented, native menus, scenes | `examples/settings` | `src/main.rs`, `scripts/*.json` |
| React-style inbox: `Latest`/poll, controlled inputs, modal, a11y, headless tests | `examples/react-port` | `src/lib.rs`, `tests/port.rs`, `react/App.tsx` |
| Every `rune-kit` component/story + theme/scale/reduced-motion variants | `examples/kit-gallery` | `src/stories/**`, `src/lib.rs` |
| App shell (sidebar/split/toolbar/page), table, tree, diff, rich editor | `crates/rune-kit/examples/*.rs` | `shell.rs`, `table.rs`, `tree.rs`, `diff.rs`, `rich_editor.rs` |
| 60-120 Hz live values without view rebuilds | `examples/live-values` | `src/main.rs` |
| Vector shapes, paths, SVG, image sampling/tinting | `examples/shapes` | `src/main.rs` |
| Freehand canvas, custom cursor, drag/pan, extra mouse buttons | `examples/sketch` | `src/main.rs` |
| Background/tray app, windowless lifetime, overlay HUD | `examples/background` | `src/main.rs` |
| Transparent always-on-top overlay, multi-window, `Live` cursor | `examples/overlay`, `examples/overlay-lab` | `src/main.rs` |
| Liquid Glass — system materials, frosted bar, refracting lens | `examples/glass-card`, `examples/glass-panel`, `examples/frosted-bar`, `examples/lab`, `examples/showreel` | `glass-card/src/main.rs`, `frosted-bar/src/main.rs`, `lab/src/gfx/scenes/layers.rs`, `showreel/src/scenes/tabs.rs`, `references/liquid-glass.md` |
| Lottie / Bodymovin animation playback | `examples/lottie-lab` | `src/main.rs` (`LottieCache`, `LottieControl`, `lottie(..)`, `lottie_static`) |
| App bar, pull-to-refresh, sortable list, timeline, node graph, media viewer | `examples/kit-gallery/src/stories/**` | `crates/rune-kit-core/src/{app_bar,pull_to_refresh,sortable,timeline,node_graph,media_viewer}/` |
| Video/audio player, native video surfaces | `examples/video-player`, `examples/video-tiles` | `src/main.rs` |
| Custom GPU effects/compositor (`rune-fx`, `rune-light`) | `examples/cursed-settings`, `examples/lab`, `examples/gpu-compute`, `examples/showreel` | `src/**` |
| File drag-out, file drops, rich clipboard | `examples/drag-out`, `examples/drop-files`, `examples/rich-clipboard` | `src/main.rs`, `scripts/*.json` |
| Electron-style multi-window app, tray, menus, dialogs, notifications | `examples/electron-port` | `src/main.rs`, `src/desktop.rs` |
| Multi-window notes app + borderless launcher panel | `examples/launcher` | `src/main.rs` |
| Web (wasm32) app, React island, code splitting, fetch | `examples/web-hello`, `examples/web-react-island`, `examples/web-showcase`, `examples/web-split`, `examples/fetch` | `src/**` |
| Storybook/playground, live tuning knobs | `examples/playground`, `examples/knobs` | `src/main.rs` |
| Shared-element / matched motion, odometers, stress wall | `examples/matched`, `examples/odometer`, `examples/motion-bento` | `src/main.rs` |
| Mobile entry points | `examples/ios-hello`, `examples/android-hello`, `examples/android-gallery` | `src/**`, `ios/`, `android/` |
| Lean size / launch / perf benchmarks | `examples/hello-400k`, `examples/hello-floor`, `examples/launch-floor`, `examples/perf-bench`, `examples/shelf-bench` | `src/main.rs`, `README.md` |

## Basics and state

- **`hello`** — smallest app: one state, spring-animated switch, accessible role/label; headless test
  in the same file. APIs: `rune::run`, `AppSpec`, `El::motion`, `El::on_press`, `tok::theme`.
  `cargo run -p hello -- --snap target/hello.png --scene on`; `cargo test -p hello`.
- **`todo`** — keyed rows add/tick/remove, enter/exit presence, spring or timed progress bar. APIs:
  `El::key`, `ScrollSpec`, `Spring`, `El::transition`, `El::transition_motion`, `El::frame_motion`,
  `El::press_motion`, `tok::Theme`. `cargo run -p todo -- --snap target/todo.png`.
- **`react-port`** — side-by-side React-to-Rune inbox (`react/App.tsx` vs `src/lib.rs`) with
  Testing Library-style `tests/port.rs`. APIs: `Latest`, `App::on_ready`, `AppSpec.poll`, `memo`,
  `TextEdit`, `El::modal_tx`, `El::on_escape`, `El::focus_return`, `El::focus_group`, `El::help`,
  `Tx::announce`, `Runtime::accessibility_json`. `cargo run -p react-port -- --scene modal --snap target/react-port.png`; `cargo test -p react-port`.
- **`settings`** — full settings window: System/Light/Dark override, accent picker, sliders, toggles,
  time scale, font pickers, reactive titlebar, macOS menus. APIs: `ColorScheme`, `App::color_scheme`,
  `Tx::set_color_scheme`, `Tx::set_full_screen`, `Tx::toggle_maximized`, `AppSpec.scenes`,
  `rune::text::installed_families`, `Tx::set_font_families`, `MenuItem::{about, submenu, with_action}`,
  `El::on_drag`, `Spring`. `cargo run -p settings -- --snap target/settings.png --scene dark`.
- **`playground`** — built-in story browser (`⌘⇧D`), nested groups, variants, side controls, haptics,
  pointer lock, reveal pacing, scroll anchoring, virtual items canvas, text indent/inline boxes,
  element inspector, pointer-pick overlay. `cargo run -p playground -- --snap target/playground.png --playground`.
- **`knobs`** — live tuning card with `rune-knobs` (`⌃⌥⌘K` panel). `cargo run -p knobs -- --snap target/knobs.png --scene open`.
- **`fetch`** — cross-target JSON fetch: `spawn_local` + `web_sys::fetch` + `AppHandle::update_if`
  on web, `Latest` on native. `cargo run -p fetch -- --snap target/fetch.png`.

## Motion and live updates

- **`live-values`** — opacity, offset, rotation, wrapped/truncated live text updated at 60–120 Hz
  from background threads without rebuilding the view (`--bench` compares vs `--rebuild`). APIs:
  `Live<f32>`, `Live<[f32; 2]>`, `LiveText`, `El::live_opacity`, `El::live_offset`,
  `El::live_rotation`, `El::live_text`, `Live::smooth`. `cargo run -p live-values -- --snap target/live-values.png --at 2`.
- **`matched`** — shared-element geometry flight (`El::matched`, `matched_in_place`, `matched_motion`,
  `Transition`, `Pixels`, `ImageCache::rgba_into`, `SurfaceFit`). `cargo run -p matched -- --snap target/matched.png --scene one`.
- **`odometer`** — `rune-kit::RollingText` odometers and right-aligned headers (`El::width_leads`,
  `El::ride_trailing`). `cargo run -p odometer -- --snap target/odometer.png`.
- **`frosted-bar`** — long list under an in-window blurred bottom bar (`El::backdrop_blur` with
  `BackdropBlur` sigma/tint scenes; `El::scroll`, `El::on_scroll_offset`, `ScrollPos`, `ScrollSource`). `cargo run -p frosted-bar -- --snap target/frosted-bar.png --theme dark`.
- **`motion-bento`** — 12-tile control center + seeded chaos stress wall, presentation-latency HUD;
  shared model crate `motion-bento-chaos` (`Live`, `memo`, `App::on_frame_encoded`,
  `App::on_frame_presented`). `cargo run -p motion-bento -- --snap target/motion-bento.png --at 1.0`.

## Desktop, input, windows, and overlays

- **`drag-out`** — drag files/app bundles/text/custom MIME + Copy/Move + hotspot icon out of a Rune
  window (macOS/Windows/Wayland/X11). APIs: `DragItem`, `DragImage::hotspot`, `DragOutcome`,
  `El::drag_out`, `El::on_drag_start`, `El::on_drag_end`. `cargo run -p drag-out -- --scene custom-mime --tree`.
- **`drop-files`** — targeted drop zones, state-aware `accepts_drag`, dragged-path preview, passive
  ancestor observers, multi-file Open dialog, macOS system-opened files. APIs: `El::on_drop_files`,
  `El::accepts_drag`, `El::on_drop_hover`, `Tx::open_files`, `App::on_open_files`, `Tx::open_path`,
  `Tx::reveal_path`. `cargo run -p drop-files -- --script examples/drop-files/scripts/drop.json --frames 120 --every 8 --cols 5 --strip target/drop-files.png`.
- **`rich-clipboard`** — plain/HTML/RTF clipboard read/write, spellcheck, floating selection bar,
  byte-offset hit-testing, mention pills, caret/selection readout. APIs: `ClipboardContent`,
  `TextEdit`, `text_input`, `El::on_pill_press`, `El::on_input_selection`, `El::on_input_copy`,
  `PillStyle`, `SpanBox`, `El::overline`, `LineFill`, `El::spellcheck`, `Tx::copy`. `cargo run -p rich-clipboard -- --scene decorations --snap target/rich-clipboard.png`.
- **`sketch`** — freehand canvas, custom 2x PNG cursor, right-button pan, extra buttons, resize
  cursors. APIs: `Cursor::Image`, `CursorImage::png`, `Cursor::Resize*`, `Shape`, `canvas`,
  `El::on_drag`, `El::pointer_buttons`, `El::on_button`. `cargo run -p sketch -- --snap target/sketch.png`.
- **`background`** — windowless/background lifetime over stdin, optional tray (`--tray`), native
  handle inspection, HUD/clickable overlays. APIs: `App::windowless`, `App::overlay`,
  `App::on_window`, `WindowHandle::with_raw_handle`, `OverlayHandle`, `Tray`, `TrayIcon::template`.
  `cargo run -p background -- --snap target/background.png --scene ticked`.
- **`electron-port`** — Electron-to-Rune desktop demo: shared-state document windows, restored
  geometry, native menus + context menus, Open/Save dialogs, tray, notifications, deep links,
  unsaved-change prompts, Dock/taskbar badge. APIs: `App::shared_window`, `SharedWindowSpec`,
  `App::on_placement`, `App::menu_item`, `MenuItem`, `Tx::popup_menu`, `Tx::open_files`,
  `Tx::save_file`, `Tray`, `rune_notify::post`, `rune::single_instance`, `App::on_open_url`,
  `App::on_close_request`, `App::on_quit_request`, `Tx::set_document_edited`,
  `WindowHandle::set_taskbar`. `cargo run -p electron-port -- --scene unsaved-close --snap target/electron-port.png`.
- **`launcher`** — multi-window notes app + borderless `⌘Space` launcher panel with resize grips and
  themed icons, composable under `--desktop`. APIs: `rune::run_windows`, `WindowSpec`,
  `WindowOptions::launcher_panel`, `MacWindowOptions`, `Tx::set_represented_file`,
  `Tx::set_document_edited`, `App::on_close_request`, `El::window_resize`, `ResizeEdge`,
  `App::global_shortcut`, `ImageCache::themed_icon`. `cargo run -p launcher -- --window notes --scene unsaved-close --snap target/launcher.png`.
- **`overlay`** — control window + transparent click-through overlay per display sharing a `Live`
  cursor. APIs: `rune::run_windows`, `WindowOptions::overlay`, `WindowHandle`, `Live`.
  `cargo run -p overlay -- --window overlay-0 --snap target/overlay.png --at 2`.
- **`overlay-lab`** — multi-display overlay pill, work-area readout, full-screen picker, native
  borderless window, capture-exclusion toggle. APIs: `App::overlay`, `Display::work_area`,
  `WindowsWindowOptions`, `WindowSpec::exclude_from_capture`, `OverlayOptions`. `cargo run -p overlay-lab -- --scene work-area --snap target/overlay-lab.png`.
- **`glass-card`** / **`glass-panel`** — system materials (`Glass`, `Popover`, `Sidebar`, `Backdrop`
  with `MaterialParams`), `--overlay` springing pill, macOS non-activating overlay panels,
  cap-overflow fallback. APIs: `El::system_material`, `El::system_material_with`, `SystemMaterial`,
  `MaterialParams`, `App::max_native_materials`, `MacWindowOptions`, `OverlaySpec`, `RunOptions`. `cargo run -p glass-card -- --window card --scene overflow --tree target/glass-card.json`.

## Graphics, media, and compositing

- **`shapes`** — vector strokes/fills, compound paths with holes, SVG path data, Bézier/waveforms,
  cutouts, nearest-neighbour pixels, tinting, wrapped/tiled images, memoized canvases. APIs:
  `Shape`, `Path`, `FillRule`, `LineCap`, `ImageFilter`, `PixelsWrap`, `canvas`, `memo`,
  `El::cutout_circles`, `El::pixels_tint`, `El::pixels_wrap`. `cargo run -p shapes -- --snap target/shapes.png --at 1.5`.
- **`video-player`** — play video/audio files or URLs with scrub, frame step, mute, loop, output
  device. APIs: `Player`, `PlayerState`, `SurfaceFit`, `Waker`. `cargo run -p video-player -- --snap target/video-player.png --at 0.6`.
- **`video-tiles`** — four live video surfaces from a background producer + headless bench. APIs:
  `NativeSurface`, `ByteFrame`, `SurfaceFit`, `native_surface::macos::PixelBuffer`. `cargo run -p video-tiles -- --snap target/video-tiles.png --scale 2`.
- **`cursed-settings`** — settings window triggering `rune-fx`/`rune-light` via a `Compositor`
  (also a good `rune-kit` usage sample: `Button`, `Switch`, `TextInput`, `Toast`, `ToastRegion`).
  `cargo run -p cursed-settings -- --snap target/cursed-settings.png --scene fire`.
- **`gpu-compute`** — app-embedded compute renderer with indirect dispatch, worker-built pipelines,
  pipeline cache. APIs: `El::effect`, `Compositor`, `Renderer::draw_with`, `EffectSite`, `Frame::gpu_handle`.
  `cargo run -p gpu-compute -- --snap target/gpu-compute.png --scale 2`.
- **`showreel`** — clock-driven showcase scenes for frame-exact `--video` captures. `cargo run -p showreel -- --scene deploy --snap target/showreel.png --at 1.0`.
- **`lab`** — lighting/glass/effects sandbox with live knobs (`--scene lamp|flashlight|gi|keys|godrays|glow|pulses|electric|fire|motion|lens|lens-frost|lens-veil|extras`)
  including the interactive **Liquid glass** (`lens`) scene: drag the glass, click for a shockwave.
  `cargo run -p lab -- --scene lamp --snap target/lab.png`; release play: `cargo build --release -p lab && ./target/release/lab`.

- **`lottie-lab`** — Lottie (Bodymovin JSON) playback on the retained `VectorScene` pipeline: a live
  `LottieControl` driven from `poll` with zero view rebuilds, beside the same animation frozen
  through `lottie_static`; Lottie parsing/caching lives in `rune-vector`/`rune-image` (`Lottie`,
  `LottieCache`, `LottieControl`, `lottie(..)`, `lottie_static(..)`), enabled via `rune`'s `json`
  feature. `cargo run -p lottie-lab -- --snap target/lottie.png --at 1.2`.

## Components, scripting, web, and benchmarks

- **`kit-gallery`** — every `rune-kit` component story (`--kit neutral|palette`, `--scene <story-id>`,
  `--theme dark`), including newer `AppBar`, `PullToRefresh`, `Sortable`, `Timeline`, `NodeGraph`
  (labels, read-only ports, box-zoom marquee), `ZoomPan`, `WheelPicker`, `MediaViewer`, `Sheet`,
  `Drawer`, `SwipeRow`, `NumberPad`, `FindBar` families. `cargo run -p kit-gallery -- --scene ui-button--variants --snap target/kit-gallery.png --theme dark --size 720x300`.
- **`psychoscript-panel`** — pure-Rust sandboxed JS (PsychoScript) UI script with live file watch,
  `ui.virtualList`, props showcase. APIs: `rune_psychoscript::{Script, Sources, ScriptOptions}`.
  `cargo run -p psychoscript-panel --bin psychoscript-panel -- --snap target/psychoscript-panel.png`.
- **`web-hello`** — responsive chat layout, safe areas, text input, clipboard, wasm32 entry, RTL and
  pointer-lock scenes. `cargo run -p web-hello -- --snap target/web-hello.png`; build with `scripts/web-build.sh web-hello`.
- **`web-react-island`** — React-hosted Rune panel (JSON props in, bubbling `CustomEvent`s out).
  APIs: `rune::web::register_json_island`, `mount_rune_island`, `JsIslandHandle`, `IslandHost::emit_value`.
- **`web-showcase`** — switch, spring picker, throwable puck on an existing page canvas. `scripts/web-build.sh web-showcase`.
- **`web-split`** — end-to-end wasm code splitting (`#[rune::split]`, `SplitSlot`, `LazyView`,
  `rune_headless::split`). `cargo run -p web-split -- --scene settings --snap target/web-split.png`; `scripts/web-build.sh web-split --split`.
- **Labs/benches:** `hello-400k` (lean release profile), `hello-floor` (min window memory),
  `launch-floor` (min first-frame launch cost), `perf-bench` (deterministic headless benchmark suite),
  `shelf-bench` (7,300-item virtualized image shelf), `kit-bench`, `site-scenes` (home-page stills).
  See each `README.md` and `examples/README.md`.

## `crates/rune-kit/examples/*.rs` (run with `cargo run -p rune-kit --example <name>`)

- `shell.rs` — full app shell: `Sidebar`, `SidebarRow`, `SidebarPeek`, `SidebarToggle`, `SplitView`,
  `Toolbar`, `Page`, reorder/rename, virtual list (`-- virtual`), snapshots `-- --snap ... --theme dark`.
- `table.rs` — 100k-row sortable/resizable/selectable `Table` + `TableState`.
- `tree.rs` — repository changed-files `Tree` with filter field and line counts (`--big` = 50k files).
- `diff.rs` — `DiffView`: unified/split, word highlights, syntax, context folds, review annotation.
- `rich_editor.rs` — rich-text composer: formatting bar, `@` mention pills, syntax decorations.
- `tab_strip.rs` — `TabStrip` across titlebar and side, drag reorder, tear-out, close.
- `scroll_x.rs` — horizontal `El::scroll_x` filmstrip + wide markdown code/table (`--features markdown`).
- `number_field.rs` — bounded whole-number and decimal fields.
- `shortcut_recorder.rs` — shortcut capture UI and conflict handling.
- `markdown_math.rs` — inline/display math in Markdown (`--features markdown,math`).
- `mermaid_snap.rs` — a Mermaid fence rendered in Markdown (`--features mermaid`).
- `glyphs.rs` — built-in glyph catalog.

## `crates/rune/examples/*.rs` (low-level probes)

Useful when debugging internals: `cache_pan_zoom.rs`, `canvas_input.rs`, `custom_titlebar.rs`,
`embed_window.rs`, `growth_reorder.rs`, `matched_zoom.rs`, `scroll_anchor.rs`, `scroll_keys.rs`,
`sticky.rs`, `text_glide.rs`, `virtual_items_bench.rs`, `window_resize.rs`, `popup_menu.rs`,
`split_lazy.rs`, `rewind_cost.rs`, `runecap_viewer.rs`, etc. (run with `cargo run -p rune --example <name>`).

## How to study and reuse an example

1. Read the `//!` header in `examples/<name>/src/main.rs` (or `src/lib.rs`) — it states the lesson and
   the exact headless command.
2. Read `Cargo.toml` for required features (`rune-kit` features, `rune` features, dev-deps).
3. Run it headlessly and inspect output: `cargo run -p <name> -- --snap target/x.png --scene <s>`,
   `--tree target/x.json`, or `cargo test -p <name>` (examples with `tests/`, e.g. `react-port`).
4. Check `scripts/` (JSON input scripts) and `tests/` (headless Runtime tests) inside the example.
5. For `rune-kit`, browse stories in `examples/kit-gallery/src/stories/` and `crates/rune-kit/examples/`.
6. Recent changes to an example: `git log -p -- examples/<name>` (from `<RUNE_ROOT>`).
7. Copy the smallest example that matches your need into your app, then strip it down. Do not
   copy repo-internal scripts into external apps; use `rune new` / `rune dev` / `rune bundle` instead.

For glass/material work, read `references/liquid-glass.md` first; it maps Apple-grade design rules onto the three Rune tiers and names the exact compiled examples to copy from.
