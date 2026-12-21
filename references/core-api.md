# Rune core API cheat sheet

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Always confirm exact signatures in `<RUNE_ROOT>/docs/api-index.md` (generated from source;
`rg "El::name" docs/api-index.md`) or in `crates/rune-el/src/el/`, `crates/rune-host/src/app/`.
This file is a map, not a substitute for the index.

## App and lifecycle

`AppSpec<S>` is built as a struct literal with `..AppSpec::new(title, (w, h), init, view)`:

| Field | Meaning |
| --- | --- |
| `title`, `size: (f32, f32)` | Window title and logical-point size |
| `init: fn() -> S` | Initial state constructor (or use `AppSpec::without_init` + `App::with_state` / `App::init` / `with_init`) |
| `view: fn(&S, &mut Cx<S>) -> El` | Pure view function |
| `scenes: &'static [(&'static str, fn(&mut S))]` | Named states for `--scene NAME` snapshots/tests |
| `setup: Option<fn(&mut S, Waker)>` | Runs once at startup; keep the `Waker` for background threads |
| `poll: Option<fn(&mut S, f64, &mut Tx) -> bool>` | Runs at start of every frame with seconds since start; return `true` only if visible state changed |
| `on_key: Option<fn(&mut S, &KeyEvent, &mut Tx) -> bool>` | Unhandled keys (or all keys when nothing focused); `true` consumes |
| `fonts`, `families`, `min_size` | Font bytes / sans+mono family names / minimum resizable size (default 420×400) |

**Warning:** apps build `AppSpec`, `Env`, `PaletteSeed`, `TextStyle`, `RunOptions`, `ScrollSpec`,
`Span`, `ByteFrame`, `SurfaceDraw`, `LayerSpec`, `WindowSpec<S>` as struct literals — adding a pub
field is breaking upstream. Use builder methods instead.

`rune::run(spec)` / `App::new(spec).run()` starts the event loop. `App` builders (chain before `.run()`):

- **Startup/perf:** `on_ready(|&WindowHandle| ..)` (runs after frame 1 — put network, indexing, tray,
  secondary windows here), `init_send`, `prewarm_effects`, `args(argv)` (read Rune flags from explicit
  argv), `gpu_memory_policy`, `cpu_first`, `keep_awake`.
- **Hooks:** `on_key`, `on_key_capture` (window-wide keymap before focused elements),
  `on_key_up_capture`, `on_close_request`, `on_quit_request`, `on_open_url`, `on_open_files`,
  `on_placement`, `on_close`, `on_window`, `on_rest`, `on_frame_drawn`, `on_frame_encoded`,
  `on_frame_presented`, `dev_state(save, restore)`.
- **Windows/hosts:** `rune::run_windows(...)` + `WindowSpec`, `App::window::<T>(spec)`,
  `App::shared_window(SharedWindowSpec<S>)` (secondary window over the same state `S`),
  `App::overlay(OverlaySpec<T>, state)`, `App::windowless()`, `App::keep_running()`,
  `rune::single_instance(id)`, `App::global_shortcut(accel, handler)`, `App::global_shortcut_hold`,
  `App::global_double_press`.
- **OS integration:** `menu`, `menu_item(MenuItem<S>)`, `global_shortcut(accel, handler)`,
  `window_options(WindowOptions)`, `windows_window(WindowsWindowOptions)`,
  `color_scheme(ColorScheme)`, `window_backdrop`; tray via `rune::tray` (`Tray`, `TraySpec`),
  login item via `rune::set_login_item` / `rune::login_item_status`, Spotlight via
  `rune::spotlight_index` etc., credentials via `rune::credentials`, haptics via `Tx::haptic`,
  notifications via `rune_notify::post`.
- **Testing/agent:** `strict_keys(true)`, `headless_runtime(size, env)` and
  `headless_runtime_with_on_ready(size, env)` -> `Runtime<S>`, `playground(...)`,
  `App::handle() -> AppHandle<S>` (thread-safe: `update`, `update_if`, `open_window`,
  `open_shared_window`, `quit`, `hide`/`show`), `App::with_state`, `App::with_saved_state`.

`rune::open_window` opens another typed window on the same loop; `WindowHandle` controls native
title/size/full-screen/placement/taskbar.

## Element builders (`El`)

Factories: `row()`, `col()`, `el()` (row/flex), `text(..)`, `rich(..)`, `text_input(&edit, style)`,
`canvas(..)` (vector shapes), `spacer()`, `hairline()`. `El::child(el)` / `.children(iter)` append;
`El::key("...")` sets sibling identity (required for stateful/animated list rows).

**Sizing & layout:** `w`, `h`, `size`, `w_full`, `h_full`, `w_fit`, `h_fit`, `min_w`, `min_h`,
`max_w`, `max_h`, `max_w_full`, `max_h_full`, `grow(g)`, `shrink()`, `aspect_ratio`, `aspect_fit`,
`padding`, `px`, `py`, `pt/pr/pb/pl`, `mx/my/mt/mr/mb/ml`, `gap`, `row_gap/col_gap`,
`items_start/center/end`, `items_center` (= `center_y`), `justify_start/center/end/between/around`,
`center`, `self_start/center/end/stretch`, `absolute(l,t)`, `absolute_frac`, `relative`,
`top/right/bottom/left`, `*_frac`, `z_index`, `hidden(bool)`, `display`, `position`,
`grid_columns(&[GridTrack])`, `grid_rows`, `grid_place(col, colspan, row, rowspan)`,
`auto_fit_columns(min_w)`, `auto_fill_columns`, `auto_fit_rows`, `auto_fill_rows`,
`flex_wrap`, `order`, `overflow`.

**Visuals:** `fill(Color)`, `fill_gradient(..)`, `background`, `radius(r)`, `radius_each(..)`,
`continuous_corners`, `border(width, color)`, `border_sides([t,r,b,l], color)`, `border_layout()`,
`border_gradient`, `border_linear_gradient`, `border_dash`, `box_shadow(Shadow)`, `shadow`,
`opacity`, `blur`, `backdrop_blur`, `system_material(SystemMaterial::{Glass, Popover, Sidebar})`,
`blend_mode`, `clip`, `clip_soft(r)`, `clip_rounded(r)`, `clip_xy`, `mask_linear`, `mask_fade_x/y`,
`transform`/`translate`/`scale`/`rotate`, `pixel_snap_offset(false)`, `effect(..)`,
`retained_layer(..)`, `cutout_circles`, `image_filter`, `pixels_*`, `cache()`/`cache_key(k)`.

**Text:** `font(type_::TITLE | type_::BODY | type_::LABEL | TextStyle)`, `color`, `size`, `weight`,
`wrap()`, `wrap_mode`, `truncate()`, `truncate_middle()`, `truncate_head()`, `truncate_fade()`,
`line_height`, `letter_spacing`, `align(Align)` / `align_y(Align)` (text nodes only), `selectable`,
`spans`/`decorations`, `overline(start, end, color)`, `double_underline`, `code_*`, `hanging_indent`,
`text_indent`, `pill_*`, `placeholder`, `caret`, `caret_color`.

**Interaction:** `on_press(|s| ..)` / `|s, tx| ..` / `|s, ev, tx| ..`, `on_drag(|s, &mut Drag, tx| ..)`,
`on_double_press`, `on_secondary_press`, `on_hover`, `on_hover_change`, `hover_delays(enter, leave)`,
`on_focus_change`, `on_focus_lost`, `on_key(|s, &KeyEvent, tx| -> bool)`,
`on_key_preview`, `on_key_up`, `on_key_any`, `key_layer`, `on_escape`, `on_submit`,
`on_input_change`, `on_edit(|s| &mut s.field)`, `on_input_key`, `on_input_selection`, `on_paste`,
`on_drop_files`, `accepts_drag`, `drag_out`, `on_scroll`, `on_scroll_offset`,
`on_layout`, `on_layout_any`, `on_visible`, `on_mount`, `on_button`, `pointer_buttons`,
`pointer_lock`, `on_any_press`, `hover_fill`, `press_fill`, `hover_border`, `press_border`,
`hover(..)`, `press(..)`, `hover_group()`, `cursor(Cursor)`, `focusable(bool)`, `focus_group()`,
`focus_follows()`, `focus_ring`, `focus_selected`, `default_button()`,
`press_on_return()`, `tab_index`, `inert`, `disabled(bool)`, `aria_disabled(bool)`, `checked(bool)`,
`expanded(bool)`.

**Motion:** `motion(Spring)` (subtree layout/colour spring), `transition(Transition::opacity() |
Transition::scale(1.04) | Transition::slide() | ..)` (enter/exit presence), `transition_motion(enter, exit)`,
`frame_motion(Curve)`, `press_motion(press, release)`, `press_scale`, `press_offset`,
`animated_width/height/height_auto(value, anim)`, `enter_in_instant()`, `matched(key)`,
`matched_in_place`, `matched_motion`, `child_exit`, `live_*` bindings. Types: `Spring::new(duration,
bounce)`, `Curve::tween(secs, Easing::EASE_OUT)`, `Sequence::repeating`, `Play::after`, `Anim::INSTANT`.
Nothing animates on frame 1. `Tx::instant()` snaps state updates. Reduce Motion swaps spatial travel
for fades (`Cx::is_reduced_motion()`).

**Scrolling & lists:** `.scroll(ScrollSpec)` (vertical), `.scroll_x(ScrollSpec)`, `.scroll_xy(...)`,
`ScrollSpec::stick_bottom()`, `ScrollSpec::default()`, `.virtual_rows(count, estimated_row_height, key_fn, build_fn)`,
`.virtual_items(..)`, `.virtualize(..)`, `.scroll_anchor(..)`, `.no_scroll_anchor()`,
`.sticky_top/bottom/left(..)`, `.overscroll(..)`.

**Overlays, modals, popovers:** `.modal(click_outside, |s| dismiss)` / `.modal_tx(click_outside,
|s, tx| ..)` (focus trap + background inert), `.modal_scope(host_key)`, `.on_escape(|s, tx| ..)`,
`.focus_return("trigger_key")`, `.autofocus()`, `.anchored(key, Side::Bottom, Align::Start, gap)` /
`.anchored_fit(...)` / `.anchored_in(boundary_key)` / `.anchored_rect(rect, side, align, gap)`,
`.help("tooltip")`, `Tx::popup_menu(menu, anchor, on_pick)` (`rune-kit` wraps these as
`Popover`/`HoverCard`/`Menu`/`Select`/`Tooltip`; its `ScrollBarStyle` adds `.scroll_bar(&k)` /
`.scroll_bars_xy(&k)` to scroll elements).

**Accessibility:** `.role("button" | "switch" | "dialog" | ...)`, `.label("...")`, `.help("...")`
(also tooltip), `.key(..)` (automation ID), `.checked`, `.expanded`, `.selected`, `.a11y_value`,
`.described_by`, `.invalid`, `.busy`, `.live(LiveRegion::..)` or `Tx::announce(text, LiveRegion::..)`,
`.a11y_hidden()`, `.a11y_action(id, label, |s, tx| ..)`, `.on_a11y_action(..)`,
`.a11y_selected`, `.a11y_exclude(range)`, `.a11y_replace(range, label)`. Icon-only buttons need
`.label(..)` or `.help(..)`. Composite widgets bubble actions via `El::on_a11y_action`.

## Cx (read-only context passed to `view`)

- Environment: `cx.system_dark()`, `cx.locale()`, `cx.system_languages()`, `cx.safe_area()` (mobile
  notches/keyboard), `cx.keyboard_inset()`, `cx.accent()`, `cx.focus_color()`, `cx.env()`,
  `cx.is_reduced_motion()`, `cx.is_maximized()`, `cx.is_full_screen()`, `cx.window_size()`,
  `cx.hover_none()`, `cx.a11y_active()` (scale via `cx.env().scale` / `cx.zoom` override).
- Layout reads (use sparingly in `view` — reads are tracked; coarse predicates avoid re-commits):
  `cx.layout_size(key) -> Option<[f32; 2]>`, `cx.layout(key) -> Option<[f32; 4]>`, `cx.layout_with(key, |rect| ..)`,
  `cx.window_layout(key)` (re-runs view on scroll — avoid), `cx.window_layout_with(key, |r| ..)`,
  `cx.anchor_placement(key)`.
- Appearance overrides: `cx.foreground(color)`, `cx.focus_ring(w, offset, color)`,
  `cx.keyboard_focus_only()`, `cx.help_look(..)`, `cx.reduced_motion(bool)`, `cx.zoom(..)`.
- System/titlebar: `cx.chrome_insets()`, `cx.titlebar_*`, `cx.current_url()` (web).

## Tx (side-effect handle in handlers)

`Tx` requests work for after the handler's frame commits; it does not mutate `S` directly.

- Frame/commit: `tx.instant()` (apply with no animation), `tx.live_only()` (only `Live` values
  changed — skip `view`/layout), `tx.wake_after(secs)` / `tx.wake_at(t)` /
  `tx.wake_at_unix(ms)`.
- Focus/scroll: `tx.focus(key, ring)`, `tx.focus_in(scope, key, ring)`, `tx.focus_when_shown(key,
  ring)`, `tx.return_focus(key, ring)`, `tx.scroll_into_view(key)`, `tx.scroll_into_view_in(..)`,
  `tx.scroll_center(..)`, `tx.focused() -> Option<&str>`, `tx.focused_path()`,
  `tx.focus_visible()`, `tx.focus_within(key)`.
- Windows/app: `tx.set_title(s)`, `tx.close_window()`, `tx.quit()`, `tx.focus_window(key)`,
  `tx.open_shared_window(spec)`, `tx.set_full_screen(bool)`,
  `tx.toggle_maximized()`, `tx.set_color_scheme(ColorScheme)`, `tx.set_font_families(sans, mono)`,
  `tx.set_represented_file(path)`, `tx.set_document_edited(bool)`.
- OS: `tx.copy(text)`, `tx.copy_rich(ClipboardContent)`, `tx.copy_image(&image)`,
  `tx.open_files(opts, |s, result, tx| ..)`, `tx.open_file(..)`, `tx.save_file(..)`,
  `tx.popup_menu(menu, anchor, |s, picked, tx| ..)`, `tx.open_url(url)`, `tx.open_path(path)`,
  `tx.reveal_path(path)`, `tx.haptic(Haptic)`, `tx.announce(text, LiveRegion)`,
  `tx.text_focused()`, `tx.key_inferred()`, `tx.clock()`.
- `tx.live_only()` example: a drag handler updating `Live<f32>` camera values avoids re-running `view`.

## State patterns

### Controlled text input

Store a `rune::TextEdit` in `S` (default/`TextEdit::new("...")`); bind with `on_edit`:

```rust
use rune::{Cx, El, TextEdit, col, text_input, type_}; // type_ via tok::type_
struct State { body: TextEdit, submitted: Option<String> }

fn view(s: &State, _: &mut Cx<State>) -> El {
    col().child(
        text_input(&s.body, tok::type_::BODY)
            .key("body-editor")
            .min_h(160.0)
            .return_inserts_newline(true)      // plain Return inserts \n; Cmd/Ctrl+Return submits
            .on_edit(|s: &mut State| &mut s.body)
            .on_submit(|s: &mut State, _tx| s.submitted = Some(s.body.text.clone())),
    )
}
```

- `text_input` is multi-line by default, but Return submits unless `.return_inserts_newline(true)`.
- Read text with `s.body.text`; selection/caret APIs live on `TextEdit`; `on_input_change` fires after
  edits. `TextEdit` supports undo, rich `Mark`s, `Mark::Pill` chips, HTML clipboard, multi-caret.
- `TextArea`/`TextInput` in `rune-kit` wrap `TextEdit` with theming; `Field` adds label/help/error.

### Async work (`Latest<T>`, tasks, poll)

```rust
use rune::{App, AppSpec, Latest, Tx};

struct State { items: Vec<String>, loader: Latest<Result<Vec<String>, String>> }

fn poll(s: &mut State, _now: f64, tx: &mut Tx) -> bool {
    let Some(result) = s.loader.take() else { return false; };
    if let Ok(items) = result { s.items = items; }
    tx.instant();               // land late startup state without animating
    true                        // return true only when visible state changed
}

let mut spec = AppSpec::new("Inbox", (800.0, 600.0), State::default, view);
spec.setup = Some(|s: &mut State, waker| s.loader.set_waker(waker));
spec.poll = Some(poll);
let app = App::new(spec);
let handle = app.handle();
app.on_ready(move |_| {
    handle.update(|s, _| s.loader.request((), |_| Ok(vec!["a".into()])));
}).run();
```

- `Latest::request(key, work_fn)` runs on a bounded worker pool, drops stale results, wakes the UI once;
  `poll` takes the newest answer. `Latest::take()` returns `Option<T>`.
- `rune::task::spawn(async move { .. })` / `task::serve(..)` run off-thread work; use
  `AppHandle::update` / `update_if` (fenced with a request ID) from workers.
- `rune::machine`: `enum State` + pure `step(&mut State, Event) -> Effects<Effect>` with `Attempt`
  fencing for timed/async flows (see `crates/rune-core/src/machine.rs`).
- Timers: arm `tx.wake_after(secs)` / `tx.wake_at(t)` in handlers; `poll` receives the wake.

### Derived data & caching

- `rune::memo(id, version, || El)` — reuse an unchanged subtree when `version` (a `Hash` value)
  matches. Only for expensive subtrees; no dependency tracking, so verify with
  `rt.verify_memos(MemoVerifyMode::STRICT)`.
- `Tracked<T>` + `region("name", || El)` / `Selector<T>`: signal-like tracked reads with automatic
  dependency invalidation and early cutoff. `Selector::get(|| compute)` caches the `Rc<T>`.
  `region_with("name", key, || ..)` / `selector.get_or_compute(key, || ..)` add plain inputs.
  Tracks state reads only, not layout/env/time — include those in the key.
- `El::virtual_rows(count, est_h, |s, i| Cow<str> key, |s, i| El)` builds only visible rows +
  overscan; rows built in a scroll-only remount join the enclosing region's dependencies.

### High-frequency live values (no commits)

`rune::Live<f32>` / `Live<[f32; 2]>` / `LiveText`: write from handlers or threads; bind with
`El::live_opacity`, `El::live_offset`, `El::live_scale`, `El::live_rotation`,
`El::live_text`, or draw in a canvas. Handler changing only live values calls `tx.live_only()`.
`Live::smooth` for interpolation. Scaling does not clip to the box — clip an unscaled parent viewport.

### Lists, modals, focus

- Key every sibling row (`format!("item-{id}")`); use stable IDs in closures. For thousands of rows use
  `virtual_rows`; `ScrollSpec::stick_bottom()` follows new rows. `memo` for rarely changing rows.
- Modal: build it in `view` when `s.modal_open`; give the trigger `.key("new-item")`, the dialog
  `.key("new-item-dialog").role("dialog").modal_tx(true, |s, tx| { s.modal_open = false; tx.instant(); }).focus_return("new-item")`,
  first control `.autofocus()`, inputs `.invalid(err).described_by(..)`, announce errors with
  `Tx::announce(text, LiveRegion::Assertive)`. Escape closes via `.on_escape` or the modal default.
- Popovers/menus: `.anchored(trigger_key, Side::Bottom, Align::Start, 4.0)` + `.on_escape` +
  `.focus_return(trigger_key)`; `rune-kit` wraps these in `Popover`, `Menu`, `Select`, `Tooltip`.
- Toggle visibility with `El::hidden(true)` (not `if` omission) when retained scroll/focus/field state
  must survive.

### Images, canvas, shapes, media

`rune::ImageCache` decodes images off-thread (`load_scaled`, `rgba_into`, `themed_icon`), `Pixels`
updates RGBA buffers without a view commit, `canvas(Shape::new().stroke_svg(..))` / `Path::from_svg`
draw vectors, `El::effect(..)` hosts custom `Compositor` passes (`rune-fx`, `rune-light`,
`examples/gpu-compute`). Video/audio: `rune_media_av::{Player, Thumbnails, Recorder, AudioOutput}`,
`NativeSurface`, `ByteFrame`, `SurfaceFit`. File dialogs/drag-drop/clipboard/tray/menus are on `App`,
`Tx`, and `El` (see `examples/README.md`).

## Key routing order (summary)

1. Active IME preedit consumes Return/Escape. 2. `App::on_key_capture` (window-wide, before focused
elements). 3. `El::key_layer` (topmost non-exiting layer). 4. `El::on_key_preview` (outermost-first,
includes focused text fields, stops at modal/inert boundaries). 5. `El::on_key` / `on_key_any`
(innermost-first bubble; skipped while a text field has focus). 6. `default_button()` on unmodified
Return unless the focused control claims it (`on_submit`, `press_on_return()`, list/tree/table row,
link). 7. Field `on_input_key` + unmodified Escape closes topmost `El::on_escape` surface. 8.
`AppSpec.on_key` when nothing focused. 9. Built-in focus navigation (Tab/Shift+Tab, arrows/Home/End/
Page keys, Space activates, Return activates `press_on_return()` items, Escape dismisses modal).
10. Focused `TextEdit` editing. 11. Focused `AppSpec.on_key` fallback. 12. Selectable copy
(Cmd/Ctrl+A/C). 13. PageUp/PageDown/Home/End scroll nearest overflow viewport.

Modifier notes: `Mods::cmd` is Cmd on macOS/iOS and Ctrl on Linux/Windows; `Mods::ctrl` is physical
Control only; `Mods::logo` is physical Super/Win/Cmd. Scripts use `"cmd": true` for portable shortcuts.

## Theme tokens

`tok::theme(dark: bool) -> Theme` (`bg`, `card`, `card_border`, `text`, `text_secondary`,
`separator`, `control_track`, `control_off`, `indicator`, `knob`, `hover`, `press`, `shadow`,
`shadow_soft`, `edge`, `knob_shadow`), `tok::accent(i, dark)` where `i` indexes
`tok::ACCENT_NAMES = ["blue", "purple", "pink", "orange", "green", "graphite"]`,
`Theme::from_json`.

**Closed token lists — copy these names exactly; never extrapolate a sibling.** Verified against
source at the pinned rev; re-run `scripts/verify-skill.sh` after syncing upstream.

| Path | Members | Source |
| --- | --- | --- |
| `type_::*` | `BODY` (13/400), `LABEL` (12/500), `SECTION` (11.5/600), `TITLE` (13/600), `MONO_CAPTION` (12/500) | `crates/rune-core/src/tok.rs` |
| `radius::*` | `SM` 6, `MD` 8, `LG` 12 | same |
| `space::*` | `S1` 4, `S2` 8, `S3` 12, `S6` 24 | same |
| `motion::*` | `INSTANT`, `SNAP`, `SETTLE`, `REFLOW`, `GLIDE`, `MORPH`, `POP`, `DRIFT`, `CAMERA`, `LEAD`, the `*_EXIT` pairs (`SNAP_EXIT`, `SETTLE_EXIT`, `REFLOW_EXIT`, `GLIDE_EXIT`, `MORPH_EXIT`, `POP_EXIT`, `DRIFT_EXIT`, `INSTANT_EXIT`), aliases `SNAPPY`=`SNAP`, `QUICK`=`SNAP`, `DEFAULT`=`SETTLE`, `CALM`=`REFLOW`, `SMOOTH`=`GLIDE`, `PLAYFUL`=`POP`, `SLOW`=`DRIFT` | `crates/rune-motion/src/tokens.rs` (`pub use tokens as motion` in its `lib.rs`) |
| `Spring::*` (associated consts — **not** in `motion::`) | `NONE`, `SMOOTH`, `SNAPPY`, `BOUNCY`, `DEFAULT`; custom `Spring::new(duration_secs, bounce)` (`Spring::new(0.5, 0.3)` ≈ `BOUNCY`) | `crates/rune-motion/src/spring.rs` |

Names like `BOUNCY`, `GENTLE`, `DISPLAY` or `XL` are not members of those modules: the identifier
you remember may live in another namespace (`Spring::BOUNCY`). Big text is
`.font(TextStyle::new(px, weight))` — text nodes have no `.size(px)` (`El::size(w, h)` is a box
size). Preflight an app file with `python3 <skill>/scripts/check-api-names.py --app src/main.rs`
(checks `tok::`, `motion::`, `radius::`, `type_::`, `space::`, `Spring::` paths against source).

For `rune-kit` themes use `rune_theme_opencode::kit(dark)` or `Kit::neutral(dark)` /
`Kit::from_palette(PaletteSeed { bg, fg, accent })` — see `layout-and-styling.md`.
