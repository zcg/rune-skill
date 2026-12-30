# Rune layout, styling, and `rune-kit`

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Source of truth: `crates/rune/README.md` ("Layout rules", "Centering & alignment traps",
"Motion, rendering, and materials"), `crates/rune-kit/README.md`, `REACT.md`.

## Layout engine basics

`rune-layout` is Rune's own iterative SoA engine implementing Flexbox, CSS Grid, and Block over
`LayoutStore`. Defaults for **every** element: `display: flex`, `position: relative`,
`flex-shrink: 0`, `box-sizing: border-box`. `col()` is `column`; `row()`, `el()`, `text()` are `row`.
Borders paint inside the box with **zero layout width** unless `.border_layout()` is set.

### Differences from browser CSS (the ones that bite)

- **No default shrink:** children overflow a narrow row/column unless you opt in with `.shrink()`,
  `.grow(..)`, or a truncation helper (`.truncate()`, `.truncate_middle()`, `.truncate_head()`,
  `.truncate_fade()`). Those set `flex-shrink: 1` and lower automatic `min-width` to 0.
- **Content-hugging items need an explicit cap:** `.self_start()` / `.w_fit()` chip inside a column
  does not clamp to the parent; add `.max_w_full()` or `.max_h_full()`.
- **Text stays single-line until `.wrap()`**; `.wrap()` wraps at the element's width.
- **Borders take 0 pt** unless `.border_layout()`.
- **Scrolling inside flex columns:** `.grow(g)` is `flex: g 1 0` (`flex-basis: 0`), so a grown
  `.scroll(..)` inside an unbounded auto-height ancestor collapses to `0 pt`. Bound an ancestor
  height (`.h(..)` or `.h_full()`) and add `.min_h(0.0)` on every intermediate flex column above
  the scroll viewport:

```rust
col().w_full().h_full()                      // bounded root
    .child(header)
    .child(list.scroll(ScrollSpec::default()).grow(1.0).min_h(0.0).shrink())
    .child(footer)
```

## Centering & alignment traps

Every flex container defaults to cross-axis `stretch` and main-axis `flex-start`.
`items_center()` and `center_y()` are aliases for CSS `align-items: center` — so `center_y()` centers
**horizontally** inside a `col()`.

| Method | Axis (CSS) | In `row()` / `el()` | In `col()` |
| --- | --- | --- | --- |
| `.items_center()` / `.center_y()` | Cross (`align-items`) | Vertical | Horizontal |
| `.justify_center()` | Main (`justify-content`) | Horizontal | Vertical |
| `.center()` | Both axes | Both | Both |
| `.self_center()` | Child cross (`align-self`) | Vertical | Horizontal |

- `El::align` / `El::align_y` only align text inside text nodes (`text()`, `rich()`, `text_input()`);
  calling them on a container has no effect on children.
- **Alignment does not propagate through wrappers:** each container applies its own defaults
  independently. Any wrapper taller than its child (from stretch, `.h_full()`/`.w_full()`, or a taller
  sibling) re-anchors the child to `stretch`/`flex-start` unless the wrapper sets alignment or the
  child calls `.self_center()`.

```rust
// 60 pt tab-underline strip — wrong: row() stretches col() to 60 pt; items_center() centers only
// horizontally, leaving the stack pinned to the top edge (main-axis flex-start).
row().h(60.0).child(col().items_center().gap(4.0).child(text("Files")).child(underline));
// Right: center col()'s main axis too, or hug content height with .h_fit().self_center().
row().h(60.0).child(col().items_center().justify_center().gap(4.0).child(text("Files")).child(underline));

// Fixed-height slider in a padded capsule row — wrong: el().px(2.0) stretches to 38 pt and
// top-pins slider_16pt (same trap if a wrapper inside items_center() sets .h_full()).
row().h(38.0).child(el().px(2.0).child(slider_16pt));
// Right: center inside the wrapper, or override the child's cross axis with .self_center().
row().h(38.0).child(row().px(2.0).items_center().child(slider_16pt));
row().h(38.0).child(el().px(2.0).child(slider_16pt.self_center()));
```

### Fluid-width slider knob

Prefer `rune_kit::Slider::new("volume", value).fill().on_change(|s: &mut S, v: f32, _done: bool| s.volume = v).build(k)`.
For a custom track whose knob follows laid-out width, split into three CSS Grid columns
(`GridTrack::new(0.0, share)` is `minmax(0, share fr)`; `GridTrack::fr(share)` is `minmax(auto, share fr)`), scaling `frac` and `1.0 - frac` by `2.0`
so CSS Grid distributes 100% of travel width under f32 rounding:

```rust
use rune::{GridTrack, el};
let lead_share = frac * 2.0;
let trail_share = (1.0 - frac).max(0.0) * 2.0;
el().w_full().min_w(knob_d).h(hit_h).shrink()
    .grid_columns(&[
        GridTrack::new(0.0, lead_share),
        GridTrack::fixed(knob_d),
        GridTrack::new(0.0, trail_share),
    ])
    .child(el().grid_place(0, 3, 0, 1).h(bar_h).mt(track_y).radius(bar_h * 0.5).fill(track_color))
    .child(el().grid_place(1, 1, 0, 1).size(knob_d, knob_d).mt(knob_y).radius(knob_d * 0.5).fill(knob_color))
```

## Overlays, sticky headers, truncation

- `.anchored*` positions popovers/menus against an anchor key, flipping and clamping inside the window
  (or `.anchored_in(key)` boundary; `.anchored_fit` clamps both axes so long menus scroll).
  `.sticky_top/bottom/left` pin headers during paint/hit testing without re-running layout.
- Truncation: `.truncate()` (end), `.truncate_middle()`, `.truncate_head()`, `.truncate_fade()`.
- `.hidden(true)` keeps a subtree mounted (retaining scroll/focus/field state) like CSS `display: none`.
- Grid helpers: `grid_columns(&[GridTrack])`, `grid_rows`, `grid_place(col, colspan, row, rowspan)`,
  `auto_fill_columns(min_w)`, `auto_fit_columns(min_w)`, `auto_fill_rows`, `auto_fit_rows`.

## Motion, rendering, and materials (quick reference)

- **Analytic springs:** `Spring::new(duration, bounce)` tracks retarget keeping exact position and
  velocity. Layout animates per edge so stationary edges never jiggle; `Transition` keeps removed
  keyed elements mounted until exit settles; colours interpolate in premultiplied OKLab. Nothing
  animates on frame 1; `Tx::instant()` snaps updates; Reduce Motion replaces spatial travel with
  `REDUCED_FADE`.
- **Renderer:** one instanced 128-byte uber-quad pipeline draws rounded/squircle rects, borders,
  analytic Gaussian shadows (`blur = 2σ`), Oklab gradients, vector paths (`Shape`, `Area`), images,
  glyphs, with inline soft-edge clips. Windows composite in linear light by default;
  `App::srgb_blend(true)` (or `Tx::set_srgb_blend(true)`) switches a window to sRGB (gamma-space)
  blending like CSS / Core Animation.
- **Effects & backdrops (see [`liquid-glass.md`](liquid-glass.md) for the full design guide):**
  - **OS material:** `El::system_material(SystemMaterial::{Glass, Popover, Sidebar, Backdrop})` /
    `system_material_with(material, MaterialParams)` composes native macOS `NSGlassEffectView` /
    `NSVisualEffectView` / `CABackdropLayer`, Windows 11 Acrylic (`windows-system-material`), and
    Wayland blur; `App::window_backdrop(WindowBackdrop::{Mica, MicaAlt, Acrylic, Blur})` sets a
    whole-window backdrop; `App::max_native_materials` caps native views (default 4).
  - **In-window frost:** `El::backdrop_blur(BackdropBlur::new(sigma).saturate(..).contrast(..).brightness(..))`
    blurs Rune's own content behind the element; add translucent `.fill(..)`, a
    `El::border_gradient` hairline rim, `El::shadow`, and `El::continuous_corners()`. Works the same
    on every platform; skips blur under `Cx::system_reduced_transparency()`.
  - **Refractive lens:** `rune_fx::Fx::lens(LensParams { .. })` on an `El::effect(mark).effect_backdrop(true)`
    slot, drawn by a `Compositor<S>` (`App::compositor` / `App::effect_compositor`; see
    `examples/lab`, `examples/showreel`); give the slot `El::effect_fallback(..)` for CPU/web.
  - **Perf knobs & features:** `App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR)`,
    `App::backdrop_blur_batching(BackdropBlurBatching::{Exact, Auto, ElementBounds})`,
    `App::blur_policy(BlurPolicy::{Always, Auto, Disabled})`. Compile-time: in-window blur/lens
    need `rune` feature `layer-effects` (+ `uber-shaders`); system materials need `desktop-shell`
    (Windows 11 Acrylic also `windows-system-material`; macOS tunable backdrop `macos-backdrop`).
    See [`lean-builds-and-features.md`](lean-builds-and-features.md).
  - Custom GPU passes (`rune-fx`, `rune-light`, `examples/gpu-compute`) attach a `Compositor<S>`.
- **Text:** Parley shapes/wraps with a two-tier shape + line-break cache (width resizes re-break
  without reshaping). `FontSmoothing` defaults to `On` (CoreGraphics port) on macOS/Mac browsers and
  `WindfoilChromium` elsewhere; selectable via `App::font_smoothing` / `Tx::set_font_smoothing`.
- **Launch fast:** `rune::prewarm_gpu()` first in `main` on macOS; defer non-visual startup to
  `App::on_ready`; `poll` returns `true` only when visible state changed; idle windows draw nothing
  and release spare caches after 10 s. Run `scripts/app-audit <repo>` to scan for pitfalls.

## Theming (`tok`)

```rust
use rune::tok::{self, motion, radius, type_};

let t = tok::theme(dark);                 // Theme tokens: bg, text, text_secondary, card, knob,
                                          // control_off, hover, press, ...
let accent = tok::accent(0, dark);
text("Title").font(type_::TITLE).color(t.text);
el().fill(t.card).radius(radius::SM).border(1.0, t.card_border).motion(motion::SNAPPY)
```

`Theme::from_json` / `Theme::from_value` load custom themes; `rune_theme_opencode` provides
OpenCode's resolved light/dark theme (`kit(dark)` + `theme(dark)`). For custom palettes with
`rune-kit`, use `Kit::from_palette(PaletteSeed { bg, fg, accent })` (derives accessible semantic
tokens in OKLab) or `Kit::neutral(dark)`; override `k.metrics` per-component heights, padding,
radii, flat switch chrome, and `PopupBackdrop::frosted(sigma, alpha)`.

## `rune-kit` components

Crates: `rune-kit` (facade re-exporting `rune-kit-core`, default features `syntax` + `studio`) and
`rune-headless` (design-system-agnostic WAI-ARIA behavior primitives: roving focus, floating
placement, disclosure state machines, overlay dismissal). Components read only semantic tokens from
a `Kit`; nothing in the crate is OpenCode-specific.

**Conventions:** non-overlay builders end in `.build(&k)`; overlay builders take
`.build(&k, &mut layer)` and return their trigger element; mount the whole app with
`rune_kit::root(body, layer)` (returns `El`). Disabled controls drop attached handlers automatically;
`.state(State::Hover | Pressed | Focus | Disabled)` forces visual story states.

**Controls & indicators:** `Button` (10 variants × 5 `ControlSize`s, optional `.rolling(key)` and
inline `.shortcut(..)`), `IconButton`, `Link`, `Switch` (compact/standard/`.flat()`),
`SegmentedControl` (`.as_tabs()`, `.scrolls(..)`), `Checkbox`, `RadioGroup`/`RadioItem`, `Slider`,
`RangeSlider`, `ColorPicker`, `TimeField`, `DateTimeField`, `TabStrip` (+ `TabGroup` drag reorder,
tear-out), `ScrollOverflow`, `LineChart`, `BarChart`, `Badge`, `Keybind`, `Divider`, `Card`,
`Callout` (`Info`/`Warning`/`Danger`/`Success`/`Neutral`), `Accordion`, `Collapsible`, `Spinner`,
`Loader`, `Progress`, `ProgressCircle`, `Skeleton`, `ScrollBarStyle` (`.scroll_bar(&k)`,
`.scroll_bars_xy(&k)`, `windows` preset, `row_pitch`).

**Inputs & forms:** `TextInput`, `TextArea` (wrap `rune::TextEdit`: single-line, auto-grow, or
scrolling; rich marks/pills/line fills; `.plain()` composer mode; `.read_only(true)`; `on_change` /
`on_submit` / `on_blur`), `Field` (visible label, `.prefix()`/`.suffix()` help, `.error()` /
`.error_opt()` validation). Prefer `Field` + `TextInput` over legacy `TextField`.

**Overlays & menus:** `Dialog` (modal/non-modal, pinned footer, draggable header, corner resize),
`Popover`, `HoverCard` (all 12 Floating UI placements), `Select`, `Combobox` / `PopupList`
(virtualized fuzzy-filtered listbox), `Menu` / `context_menu` (checkbox/radio items, nested
`on_submenu`, viewport-clamped scrolling, `Menu::from_popup_menu`), `Tooltip`, `Toast` /
`ToastRegion`.

**App shell (`rune_kit::shell`):** `SplitView`, `Sidebar` (`SidebarSection`, `SidebarRow` with inline
rename and spring drag `Reorder`, `Sidebar::virtual_rows`, `SidebarPeek`, `SidebarToggle`),
`Toolbar`, full-window `Page` sharing traffic-light insets and drag bands.

**Tree, Table, Diff, Markdown:**

- `Tree` + `FileTree` — virtualized single-tab-stop with ARIA `tree` semantics; collapse
  single-child chains, filter ancestors, lazy-load branches; 50k nodes ~0.4 ms p50.
- `Table` + `TableState` — virtualized grid: sticky resizable/reorderable headers, sorting,
  `scroll_bar(true)`, `selectable_cells(true)`, `scroll_wide(true)`, `frozen_columns`,
  `virtual_columns` across 100k+ rows.
- `rune_kit::diff` — `diff::parse`, `FileDiff::from_texts`, virtualized `DiffView` (unified/split,
  `set_wrap(true)`, word-level highlights, syntax colouring, context folds, sticky file headers,
  line-range selection, inline review annotations).
- `Markdown::new` (feature `markdown`) — streaming-friendly CommonMark + GFM tables, cross-block
  `selectable(true)` copy, `markdown::find` byte-range highlights, `MissingImage` modes, `diff`
  fences, build-time syntax highlighting (80 languages, feature `syntax`), 17 native Mermaid diagram
  types via `mermaid` fences (feature `mermaid`, `rune-mermaid`).

**Third-party component libraries:** implement `rune_kit_core::KitExt` for typed token extensions
(`kit.ext::<MyTokens>()`, `kit.with_ext(...)`); keep `Kit { c, radius, ..Kit::neutral(dark) }` struct
update syntax so new fields get defaults; external CLI tools ship as `rune-<name>` binaries
(auto-dispatched by `rune-cli`). Test components headlessly with `rune::Runtime` +
`rune-headless` state machines. Golden a11y tests live in `rune-kit/tests/a11y` (`RUNE_BLESS=1` updates).

## Visual & motion quality rules (for Rune repo work or pixel-stable apps)

- Never feed continuous spring state into viewport-global `SnapPhase`; keep text/icons/boxes free of
  ±1 device-pixel jitter at fractional scales (1.1×, 1.25×, 1.333×, 1.5×, 1.667×, 1.75×, 1.8×, 2.0×).
- Pixel-stability tests assert stationary rect/glyph stability on every frame with
  `set_paint_keep_strict(true)`, not just before/after settle.
- Internal reels with cancel-pair offsets (like `RollingText`) call `El::pixel_snap_offset(false)`.
- Motion changes must pass `scripts/motion-audit` with their scenario added; fix findings in Rune,
  don't suppress them.
- No file I/O in the frame loop; no repeating background rewrite churn while idle.
