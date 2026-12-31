# rune-kit component reference

> `docs/kit-api-index.md` is generated from `crates/rune-headless/src` + `crates/rune-kit-core/src`
> and verified with `python3 scripts/gen-api-index.py --kit --check`; when in doubt read the source
> and the compiled examples: `examples/kit-gallery/src/stories/**` and
> `crates/rune-kit/examples/*.rs`. See `examples-catalog.md`.

## Setup and model

```toml
[dependencies]
rune = { git = "https://github.com/anomalyco/rune", rev = "<dev sha>" }
rune-kit = { git = "https://github.com/anomalyco/rune", rev = "<same sha>", features = ["markdown"] }
# ^ default features are `syntax` + `studio`; `markdown` (and `mermaid`, `math`, `media-viewer`, ...)
#   are opt-in. Drop `default-features = false` to trim unused studio widgets (see lean-builds-and-features.md).
rune-theme-opencode = { git = "https://github.com/anomalyco/rune", rev = "<same sha>" }
```

- `rune-kit` is a facade over `rune-kit-core` with default features `syntax` + `studio`; lean builds use
  `rune-kit = { ..., default-features = false, features = ["markdown"] }` etc. Per-widget features in
  `rune-kit-core`: `markdown`, `mermaid`, `math`, `syntax`, `ansi-log`, `chart`, `code-editor`,
  `extra-widgets`, `media-viewer`, `menu`, `node-graph`, `number-pad`, `shell-layout`, `sortable`,
  `swipe-row`, `table`, `timeline`, `wheel-picker`, `zoom-pan`, `studio` (umbrella).
- Components read only semantic tokens from a `Kit`:
  ```rust
  let k = rune_theme_opencode::kit(cx.system_dark()); // OpenCode theme
  // or: let k = Kit::neutral(dark);
  // or: let k = Kit::from_palette(PaletteSeed { bg, fg, accent }); // accessible OKLab derivation
  ```
  Common fields: `k.c` (colors: `bg_base`, `surface_base`, `border_base`, `text_base`, `text_muted`,
  `text_faint`, `layer_01/03`, `success/warning/danger`, ...), `k.ty` (text styles), `k.radius`,
  `k.metrics` (component heights/padding/radii), `k.glyph`. Override via struct update
  `Kit { c, radius, ..Kit::neutral(dark) }.with_ext(...)`; typed extensions implement `KitExt`.
- **Mount convention:** `rune_kit::root(body, layer)` (re-exported from `rune-headless`) returns the
  final `El`. Put anchored overlays (Dialog/Popover/Menu/Select/Toast) into `layer: Vec<El>`.
- **Builder convention:** non-overlay components end in `.build(k) -> El`; overlays take
  `.build(k, &mut layer) -> El` (usually the trigger element, so you can chain `.on_press(..)` / `.key(..)`).
  Disabled controls drop attached handlers automatically. `.state(State::Hover | Pressed | Focus |
  Disabled)` forces visual states for stories/tests.
- **Keys:** every component takes a `key` (or `.key(..)`), used for focus/automation/a11y. Scope repeated
  components (`"settings/sync"`) so they don't collide with other siblings.

## Controls

```rust
use rune::{col, row};
use rune_kit::{Button, ButtonVariant, Checkbox, Field, SegmentedControl, Slider, Switch, TextArea, TextInput};

Button::new("Save")
    .variant(ButtonVariant::Contrast)        // other variants: Ghost, ... (see ButtonVariant)
    .on_press(|s: &mut App| s.save())
    .build(k)
Switch::new(s.sync).label("Sync").on_toggle(|s: &mut App| s.sync = !s.sync).build(k)
Checkbox::new(s.remember).label("Remember").on_toggle(|s: &mut App| s.remember = !s.remember).build(k)
SegmentedControl::new(&["First", "Second"], Some(selected_index))
    .on_pick(|s: &mut App, i, _| s.tab = i)
    .build(k)
Slider::new("volume", s.volume)
    .range(0.0..=100.0)
    .label("Volume")
    .value_text(format!("{:.0}%", s.volume))
    .on_change(|s: &mut App, v, _done: bool| s.volume = v)
    .build(k)
```

- `Button::new(label)` also supports `.rolling(key)`, `.shortcut("⌘S")`, `.leading(el)`,
  `.trailing(el)`, `.icon(...)`, `.disabled(true)` (see `kit-api-index.md` / kit-gallery stories).
- **Inputs wrap `rune::TextEdit` stored in app state:**
  ```rust
  Field::new()
      .label("Name")
      .prefix("Prefix")            // optional help above
      .suffix("Suffix")            // optional help below
      .error_opt(s.name_error.clone())
      .control(
          TextInput::new(&s.name)
              .placeholder("Name")
              .on_edit(|s: &mut App| &mut s.name)
              .on_change(|s: &mut App, tx| { /* validate */ })
              .invalid(s.name_error.is_some())
              .build(k),
      )
      .build(k)
  ```
  - `TextInput` methods seen in `examples/kit-gallery/src/stories/inputs.rs`: `.placeholder(..)`,
    `.on_edit(|s| &mut s.field)`, `.on_change(|s, tx| ..)`, `.on_submit(..)`, `.invalid(bool)`,
    `.copy_button()`, `.clear_button()`, `.leading_icon(icon)`, `.large()`, `.read_only(true)`,
    `.disabled(true)`, `.state(..)`.
  - `TextArea::new(&s.body)` adds `.auto_grow(min_rows, max_rows)`, `.wrap_anywhere()`, `.read_only(true)`;
    `rune_kit::Field::new().control(TextArea::new(..).build(k)).build(k)`.
  - `Field` methods: `.label`, `.info`, `.prefix`, `.suffix`, `.error`, `.error_opt`, `.control(el)`,
    `.build(k)`.
- **Select** (overlay; trigger element returned):
  ```rust
  const MODELS: [&str; 3] = ["a", "b", "c"];
  Select::new("model", &MODELS)
      .label("Model")
      .placeholder("Pick one")
      .current(Some(s.model.as_str()))
      .open(s.open == Some("model"))
      .on_toggle(|s: &mut App| s.open = Some("model"))
      .on_close(|s: &mut App| s.open = None)
      .on_choose(|s: &mut App, v: &str, _tx: &mut rune::Tx| { s.model = v.into(); s.open = None; })
      .build(k, &mut layer)
  ```
  Also `.invalid(true)`, `.disabled(true)`, `.state(..)`, `Select::grouped(key, &[("Group", "Value"), ..])`.

## Overlays (built into `layer: &mut Vec<El>`)

```rust
// Dialog — modal/non-modal; returns nothing, builds into layer.
Dialog::new("dialog", "Confirm")
    .description("Are you sure?")
    .open(s.dialog)
    .on_close(|s: &mut App| s.dialog = false)
    .child(rune::text("Body"))
    .footer(row().justify_end().gap(8.0)
        .child(Button::new("Cancel").variant(ButtonVariant::Ghost).on_press(|s: &mut App| s.dialog = false).build(k))
        .child(Button::new("Delete").on_press(|s: &mut App| s.delete()).build(k)))
    .build(k, &mut layer);

// Popover — returns trigger; chain .on_press on it to toggle open.
Popover::new("popover-basic")
    .trigger(rune::text("Open popover"))
    .title("Popover")
    .description("Optional description")
    .child(rune::text("Popover content"))
    .open(s.popover_open)
    .on_close(|s: &mut App| s.popover_open = false)
    .build(k, &mut layer)
    .on_press(|s: &mut App| s.popover_open = !s.popover_open);

// Menu — trigger + items (use rune_kit::MenuItem, not rune::MenuItem which is the native menu type).
Menu::new("menu-basic")
    .trigger(Button::new("Open menu").build(k))
    .item(rune_kit::MenuItem::new("New file").on_select(|s: &mut App| s.new_file()))
    .separator()
    .item(rune_kit::MenuItem::new("Print").disabled(true))
    .open(s.menu_open)
    .on_close(|s: &mut App| s.menu_open = false)
    .build(k, &mut layer);

// Tooltip (builds into layer, returns trigger) and Toast.
Tooltip::new("tip").trigger(rune::text("Hover me")).text(k, "Tooltip Text").open(s.tip_open).build(k, &mut layer);
let toast = Toast::new("saved", "Saved").description("All changes stored").build(k);
layer.push(ToastRegion::new().toast(toast).build(k));
```

- `Dialog` extras: `.width(400.0)`, `.fit()`, `.click_outside(bool)`, `.close_button(bool)`,
  `.close_disabled(bool)`, `.focus_return("trigger-key")`, `.body_padded(bool)`, `.body_scrollable(bool)`,
  `.body_scroll_edge_fade(f32)` (opt-in edge fade + matching scroll margin on the built-in scrollable
  body), `.header(bool)`, `.header_action(el)`, `.footer(el)`; `Dialog::alert(key, title)` for alert dialogs.
- `Popover`: `.title(..)`, `.label(..)`, `.description(..)`, `.open(bool)`, `.on_close(..)`, `.trigger(..)`, `.child(..)`.
  `HoverCard`: `.label(..)`, `.open(bool)`, `.on_escape(..)`, `.trigger(..)`, `.child(..)`.
  `Tooltip`: `.text(k, ..)` / `.label(..)` / `.child(..)`, `.open(bool)`, `.on_escape(..)` (no `.description`/`.on_close`);
  `HoverCard` takes `.child(el)` (see `examples/kit-gallery/src/stories/overlays.rs`).
- `Menu` extras: `.standard()`, `.compact()`, checkbox/radio items, submenus (`on_submenu`), rich items;
  see `examples/kit-gallery/src/stories/overlays/menus.rs` and `field_menu.rs`.
- `Combobox` / `PopupList`: virtualized fuzzy-filtered listbox; `Combobox::new(key, &state, &options, access)`,
  `.on_choose(..)`, `.build(k, &mut layer)` — see `examples/kit-gallery/src/stories/combobox.rs`.
- `Toast`: `.description(..)`, `.icon(k, &icon)`, `.build(k)`; `ToastRegion::new().toast(toast).build(k)`.

## Containers, indicators, shell

- `Card::new().title("Title", Some(&ICON)).description("...").accent(color).build(k)`; children via `.child(..)`.
- `Callout::new().title("...").description("...").variant(CalloutVariant::Warning).icon(&ICON)
  .action(el).on_close(|s| ..).build(k)`.
- `Badge`, `Keybind`, `Divider`, `Spinner`, `Loader`, `Progress`, `ProgressCircle`, `Skeleton`,
  `Accordion`, `Collapsible`, `LineChart`, `BarChart`, `ColorPicker`, `TimeField`, `DateTimeField`,
  `TabStrip` + `TabGroup`, `ScrollOverflow`, `RangeSlider`, `RadioGroup`/`RadioItem` — see
  `docs/kit-api-index.md` and `examples/kit-gallery/src/stories/`.
- **Shell (`rune_kit::shell`, feature `shell-layout`):** `SplitView::new(main)`, `Sidebar::new()`,
  `SidebarRow`, `SidebarSection`, `SidebarPeek`, `SidebarToggle`, `Toolbar::new()`, `Page::new(main)`.
  Full working app: `crates/rune-kit/examples/shell.rs` (`cargo run -p rune-kit --example shell`).

## Data-heavy components

- **Markdown** (feature `markdown` — **not** in `rune-kit`'s default `syntax`+`studio`; enable `features = ["markdown"]`; `mermaid`/`math` imply it):
  ```rust
  Markdown::new("# Hello\n\nSome *markdown*")
      .selectable(true)
      .hard_breaks(false)
      .copy_source(true)
      .build(k)
  ```
  Features: CommonMark + GFM tables, streaming-friendly, cross-block selection/copy, `markdown::find`
  highlights, `MissingImage` modes, `diff` fences, syntax highlighting (80 languages), Mermaid diagrams,
  math (`--features markdown,math`). See `examples/kit-gallery/src/stories/hard_breaks.rs`,
  `crates/rune-kit/examples/markdown_math.rs`, `mermaid_snap.rs`.
- **DiffView** (`rune_kit::diff`): `diff::parse`, `FileDiff::from_texts`, `DiffState`/`DiffView::new(get, get_mut)`
  with unified/split, word highlights, syntax, context folds, sticky file headers, line selection,
  inline annotations. Copy from `crates/rune-kit/examples/diff.rs`.
- **Table** (feature `table`; enabled by `rune-kit` default `studio`): `Table::new(get_state, get_state_mut, len, row_id)`, `TableColumn::new(id, label)
  .flex(..)/.width(..).min(..).max(..).align(Align::End).sortable()`, `.cell(|s, i, col| Cell::text(..).muted().mono())`,
  `.on_sort(..)`, `.zebra(true)`, `.scroll_bar(true)`, `.selectable_cells(true)`, `.frozen_columns`,
  `.virtual_columns`, `TableState`. Copy from `crates/rune-kit/examples/table.rs`.
- **Tree / FileTree** (always available in `rune-kit-core`): `Tree::new(get_model, get_model_mut, label)`,
  `.row(|node, row| TreeItem::file(node, row).highlight(query).changes(added, removed).trailing(el))`,
  `.scroll_bar(true)`, `.on_menu(..)`, `.build(s, k)`; `FileTree::new().compact_folders(false).build(paths)`.
  Copy from `crates/rune-kit/examples/tree.rs` and `examples/kit-gallery/src/stories/icons.rs`.
- **CodeEditor** (feature `code-editor`): `CodeEditor::new(&edit).build(k)` (see `examples/kit-gallery`).
- **Sidebar / Shell** examples: `crates/rune-kit/examples/shell.rs`.

## Newer component families (2026-12)

- **`Timeline`** (`rune_kit::timeline`/`Timeline`): virtualized event/trace timeline with drag
  transactions, hit testing, keyboard actions, and labels (`TimelinePhase`, `TimelineEffect`).
- **`NodeGraph`** (`rune_kit::node_graph`): virtualized node/port/edge canvas with
  `connection_validator`, zoom-to-rect and box-zoom marquee, read-only passive ports +
  `show_ports`, panning on read-only nodes, RTL-unmirrored absolute layers, and localizable
  accessibility labels (`NodeGraphLabel::*`). Feature `node-graph`.
- **`ZoomPan`** / `Canvas` / `ImageZoom` / `Stage` / `Subtitles`: pan/zoom viewport helpers and
  subtitle overlays (`zoom-pan`; `media-viewer` depends on it).
- **`MediaViewer`** (feature `media-viewer`): image/video viewer with zoom, scrub, and keyboard
  actions (`ViewerMode`, `MediaViewerPhase`).
- **`WheelPicker`** (feature `wheel-picker`): inertial wheel picker (`WheelPhase`, `WheelMode`,
  `WheelRole`).
- **`NumberPad`** (feature `number-pad`): on-screen numeric keypad (`PadActionPlacement`,
  `PadAppearance`, `PadKey`).
- **`SwipeRow`** (feature `swipe-row`): swipe-to-reveal row actions with haptics (`SwipeActionTone`,
  `SwipeSide`, `SwipePhase`).
- **`Sheet` / `Drawer`** (overlays): detented sheet with desktop presentation and drag-to-dismiss
  (`SheetDetent`, `SheetPhase`, `SheetPresentation`); edge-attached drawer
  (`Drawer::attach_edge_swipe`).
- **`FindBar` / search primitives**: in-view find bar (`FindBarStatusPlacement`,
  `FindBarAppearance`, `search` helpers).
- **Data/list refinements:** `TableBleed` (`EndFirst`/`Symmetric`), `TableShrink::Optimal`,
  `ColumnResizeMode`, frozen/virtual columns; `TreeGridKeyAction`; `Sortable` (feature `sortable`,
  drag-to-reorder with announcements, `SortableAxis`, `SortablePhase`, `SortableEffect`).
- **Behavior primitives in `rune-headless`:** `AppBarConfig`/`AppBarMode`/`AppBarEvent` (pinned,
  enter-always, collapse-to-pinned-row), `PullToRefreshConfig`/`PullToRefreshPhase`/`PullToRefreshEffect`,
  `sortable`, `grip`, `dock`, `zoom_pan`, `node_graph` — reuse these for custom chrome instead of
  reimplementing gesture state.
- **Text/markdown extras:** `DiffLabel::MoreContextMayBeAvailable`, `DiffNumbers::{Both,New}`,
  `ListMarker::{Disc,Circle,Square}`, `TextStep::{Block,Cell,Head,Item,Row}`, `AlertKind::*`
  (GitHub-style alerts), `SubtitleOverlay`/`SubtitleOverlayStyle`.

## Looking up a component or debugging kit styling

1. Grep the generated index: `rg "Button::|Select::" <RUNE_ROOT>/docs/kit-api-index.md`.
2. Read the canonical source: `crates/rune-kit-core/src/<area>/<component>.rs` (or
   `crates/rune-headless/src/<primitive>.rs` for behavior primitives).
3. Read a compiled usage: `examples/kit-gallery/src/stories/<component>.rs` and
   `crates/rune-kit/examples/*.rs`; run the gallery headlessly:
   `cargo run -p kit-gallery -- --scene <story-id> --snap target/kit.png --theme dark --size 720x300`
   (`--list-scenes` lists story IDs; `--kit neutral` renders on `Kit::neutral`).
4. Theme tokens: `themes/opencode/assets/theme.json`, `themes/opencode/src/lib.rs`; custom kit via
   `Kit::from_palette(PaletteSeed { bg, fg, accent })` and `k.metrics` overrides.
5. If a story/API is missing from `docs/kit-api-index.md`, trust `crates/rune-kit-core/src/lib.rs`
   and the example source (index regeneration: `python3 scripts/gen-api-index.py --kit --check`).
