# Rune recipes (common app tasks)

Each recipe is distilled from a compiled example in `<RUNE_ROOT>` — open the referenced file
when you need the full version. If an API here disagrees with the current source, trust the source
and `examples/` (see `examples-catalog.md`).

## 1. App skeleton (recommended layout)

`rune new my-app` / `rune new my-app --path <RUNE_ROOT>` produces:

- `src/main.rs` — `State`, `rune::run(AppSpec { scenes, ..AppSpec::new(title, size, State::default, view) })`,
  plus a headless `#[cfg(test)]` test.
- `src/view.rs` — `pub fn view(s: &State, cx: &mut Cx<State>) -> El` (hot-patchable under `rune dev`).
- `rune.toml` — `[dev] patch = ["src/view.rs", "src/ui/**/*.rs"]`, `features`, `bin`.
- `Cargo.toml` — pinned `rune`, `[features] hot = ["rune/hot"]`, `[profile.rune-hot]`.

For larger apps split views into `src/ui/*.rs` helpers `fn(..) -> El` taking `&S`/`&Kit`; keep all
state in `S` and mutate it in handlers.

## 2. Toggle / button with spring

From `examples/hello/src/main.rs`:

```rust
let knob = el().key("knob").size(18.0, 18.0).radius(9.0).fill(t.knob)
    .absolute(if s.on { 18.0 } else { 2.0 }, 2.0);
let switch = el().key("switch").role("switch").label("Lights").checked(s.on)
    .focusable(true).size(38.0, 22.0).radius(11.0)
    .fill(if s.on { tok::accent(0, dark) } else { t.control_off })
    .motion(motion::SNAPPY)
    .on_press(|s: &mut State| s.on = !s.on)
    .child(knob);
```

## 3. Keyed list with add / remove / enter-exit animation

From `examples/todo/src/main.rs`:

```rust
for todo in &s.todos {
    let id = todo.id;
    let item = row().key(format!("todo-{id}")).h(36.0).px(12.0).gap(12.0).center_y()
        .radius(radius::SM).fill(t.card)
        .transition(Transition::opacity())
        .transition_motion(Curve::tween(0.20, Easing::EASE_OUT), Curve::tween(0.18, Easing::EASE_OUT))
        .child(check.on_press(move |s: &mut State| { /* find by stable id */ }))
        .child(text(todo.title.clone()).font(type_::BODY).grow(1.0))
        .child(text("Remove").on_press(move |s: &mut State| s.todos.retain(|t| t.id != id)));
    list = list.child(item);
}
// list scrolls and follows new rows:
list.scroll(ScrollSpec::stick_bottom()).shrink().min_h(0.0)
```

Use stable IDs in closures (never indices) when rows can be inserted/removed/filtered. Give the
scroll container a bounded ancestor and `.min_h(0.0)` (see `layout-and-styling.md`).

## 4. Controlled text input + submit + validation

```rust
use rune::{TextEdit, text_input};
use rune::tok::type_;

struct State { title: TextEdit, error: Option<String>, saved: Option<String> }

text_input(&s.title, type_::BODY)
    .key("title-editor")
    .return_inserts_newline(true)          // plain Return inserts \n; Cmd/Ctrl+Return submits
    .on_edit(|s: &mut State| &mut s.title)
    .on_submit(|s: &mut State, _tx| {
        let t = s.title.text.trim();
        if t.is_empty() { s.error = Some("Title is required".into()); }
        else { s.error = None; s.saved = Some(t.into()); }
    })
```

For rich fields see `examples/rich-clipboard` and `crates/rune-kit/examples/rich_editor.rs`; for a
themed field use `Field::new().label(..).error_opt(s.error.clone()).control(TextInput::new(&s.title)
.on_edit(|s| &mut s.title).invalid(s.error.is_some()).build(k)).build(k)`.

## 5. Async load with `Latest<T>` + `setup` + `poll` + `on_ready`

From `examples/react-port/src/lib.rs` and `REACT.md`:

```rust
use rune::{App, AppSpec, Latest, Tx};

struct State { items: Vec<String>, loader: Latest<Result<Vec<String>, String>> }

fn poll(s: &mut State, _now: f64, tx: &mut Tx) -> bool {
    let Some(result) = s.loader.take() else { return false; };
    if let Ok(items) = result { s.items = items; }
    tx.instant();
    true                                   // only when visible state changed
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

`Latest` drops stale replies; `on_ready` runs after frame 1 so launch stays fast. For one-off
threads use `rune::task::spawn` / `task::serve` + `AppHandle::update_if`. For cross-target fetch
see `examples/fetch` (`spawn_local` + `web_sys::fetch` on web, `Latest` on native).

## 6. Modal dialog with Escape, focus return, and announcements

```rust
if s.modal_open {
    root = root.child(
        el().key("new-item-dialog").role("dialog").label("New item")
            .modal_tx(true, |s: &mut State, tx: &mut Tx| { s.modal_open = false; tx.instant(); })
            .on_escape(|s: &mut State, _tx| s.modal_open = false)
            .focus_return("new-item")               // trigger key
            .child(text_input(&s.draft, type_::BODY).autofocus().key("draft-title")
                .invalid(s.form_error.is_some())
                .on_edit(|s: &mut State| &mut s.draft))
            .child(Button::new("Create").on_press(|s: &mut State, tx: &mut Tx| { /* validate */ }).build(k)));
}
```

On validation failure set the field `.invalid(true)` + `.described_by(..)` and call
`tx.announce("Title is required", LiveRegion::Assertive)`. See `examples/react-port/src/lib.rs` and
its `tests/port.rs` for the full flow (Escape closes + returns focus to trigger).

## 7. Long lists: `virtual_rows` + `memo` + tracked regions

```rust
region("rows", || col().growth(GrowthSpec::default()).virtual_rows(
    1_000, 24.0,
    |_: &State, i| format!("row-{i}").into(),
    |s: &State, _| el().h(24.0).w(*s.row_width),
))
```

`virtual_rows(count, estimated_row_height, key_fn, build_fn)` mounts only visible rows + overscan.
For expensive rows use `rune::memo(id, version, || El)` with an explicit `Hash` version and verify
with `rt.verify_memos(MemoVerifyMode::STRICT)` (or `RUNE_VERIFY_MEMO=1`). For signal-like caching use
`Tracked<T>` + `region` / `Selector<T>` (`Selector::get(|| compute)`). See `examples/kit-bench`,
`examples/kit-gallery`, and `crates/rune/README.md` "Derived data and reactive regions".

## 8. High-frequency live values (no view rebuild)

From `examples/live-values/src/main.rs`:

```rust
use rune::{Live, LiveText};

struct State { level: Live<f32>, cursor: Live<[f32; 2]>, caption: LiveText }
// init: Live::new(0.5), Live::new([0.0; 2]), LiveText::new("...")
// background thread writes s.level.set(v) / Live::set / Live::smooth
el().live_opacity(&s.level)
el().live_offset(s.cursor.smooth(Spring::new(0.16, 0.0)))
text("").live_text(&s.caption)
// handler that only updates live values:
tx.live_only();
```

`El::live_*` bindings paint without re-running `view`; scaling does not clip to the element's box, so
clip an unscaled parent viewport.

## 9. Keyboard shortcuts

- Window-wide capture (works while typing): `App::on_key_capture(fn(&mut S, &KeyEvent, &mut Tx) -> bool)`
  or `.on_key_preview(..)` on an ancestor. `AppSpec.on_key` is the fallback when nothing focused.
- Element-focused: `.on_key(|s, &KeyEvent, tx| -> bool)` (skipped while a `TextEdit` has focus),
  `.key_layer(..)` for popups, `.on_escape(..)` for surfaces.
- Modifiers: `Mods::cmd` = Cmd on macOS/iOS, Ctrl on Linux/Windows; `Mods::ctrl` = physical Control;
  `Mods::shift`, `Mods::alt`, `Mods::logo`. See `examples/settings` and key routing in
  `core-api.md` / `crates/rune/README.md`.

## 10. Light/dark theme and system appearance

```rust
let dark = cx.system_dark();
let t = tok::theme(dark);
let k = rune_theme_opencode::kit(dark);
```

Override native chrome: `App::color_scheme(ColorScheme::Dark)` or `tx.set_color_scheme(..)`
(`examples/settings` has a System/Light/Dark picker and macOS appearance handling). Custom palettes:
`Theme::from_json` (rune theme) or `Kit::from_palette(PaletteSeed { bg, fg, accent })` (kit tokens).

## 11. Windows, menus, tray, dialogs, notifications

- Extra windows: `App::window::<T>(WindowSpec::new(key, AppSpec::new(title, size, init, view)))`
  (returns `(AppHandle<T>, WindowHandle)`; chain `.state(state)` / builders on the spec),
  `App::shared_window(SharedWindowSpec::new(key, title, size, view))` (shared `S`),
  `Tx::open_shared_window(..)`, `rune::open_window(..)`, or `rune::run_windows(..)` for multiple
  independent windows.
- Menus: `App::menu_item(MenuItem::about() / MenuItem::submenu(..) / MenuItem::with_action(..))`,
  `App::standard_menus()` (macOS), `Tx::popup_menu(menu, anchor, |s, picked, tx| ..)`.
- Tray: `rune::Tray::new(TraySpec::new(id, title, icon).tooltip(..).menu(vec![TrayItem..]), |TrayEvent| ..)`
  installed from `App::on_ready`; update with `Tray::set_icon` / `set_menu`.
- Native file dialogs: `Tx::open_file` / `Tx::open_files` / `Tx::save_file` (feature `native-file-dialog`).
- Notifications: `rune_notify::post(..)`; deep links: `App::on_open_url`, `rune::single_instance`.
- Full patterns: `examples/electron-port/src/main.rs`, `src/desktop.rs`; `examples/launcher`;
  `examples/settings`; `examples/background`.

## 12. Drag & drop, outbound drag, clipboard

- File drops: `.on_drop_files(|s: &mut S, paths: &[PathBuf], tx: &mut Tx| ..)`, `.accepts_drag(|s, paths| bool)`,
  `.on_drop_hover(..)`; app-level `App::on_file_drag`; see `examples/drop-files`.
- Drag out: `.drag_out(|s| Some(DragItem::data(..)))` with `DragImage::hotspot(..)`; see `examples/drag-out`.
- Clipboard: `Tx::copy(text)`, `Tx::copy_rich(ClipboardContent::new(text).with_html(html))`, `Tx::copy_image(&image)`;
  rich copy/paste and pills in `examples/rich-clipboard`.

## 13. Canvas, vector shapes, images

- Vector: `canvas(Shape::new().fill_svg(..) / .stroke_svg(..))`, `Path::from_svg`, `FillRule`, `LineCap`;
  see `examples/shapes` and `examples/sketch` (freehand canvas + custom cursor + pan).
- Images: `ImageCache::load_scaled` / `rgba_into` / `themed_icon`, `Pixels::replace` / `with_rgba`,
  `El::image_filter(ImageFilter::Nearest)`, `El::pixels_tint`, `El::pixels_wrap` / `pixels_tile`;
  see `examples/shapes`, `examples/matched`, `examples/kit-gallery`.
- Custom GPU passes: `Compositor`, `El::effect`, `rune-fx`, `rune-light`; see `examples/gpu-compute`,
  `examples/cursed-settings`, `examples/lab`.

## 14. Liquid Glass chrome (toolbar / floating pill)

```rust
use rune::tok::type_;
use rune::{BackdropBlur, Color, el, text};

let glass = el()
    .key("floating-bar")
    .h(56.0).w_fit().px(20.0).gap(12.0).items_center()
    .radius(28.0).continuous_corners()
    .backdrop_blur(BackdropBlur::new(18.0).saturate(1.6).contrast(1.05))
    .fill(Color::WHITE.alpha(0.14))                 // dark: Color::BLACK.alpha(0.35)
    .border_gradient(1.0, Color::WHITE.alpha(0.35), Color::WHITE.alpha(0.08))
    .shadow(8.0, 24.0, Color::BLACK.alpha(0.18))
    .child(text("Today").font(type_::TITLE).color(Color::WHITE));
```

Rules of thumb: glass only on floating chrome, one glass surface per view, translucent fill (never
opaque on `El::system_material`), lists/forms/body cards stay solid. For native macOS/Windows chrome use
`El::system_material(SystemMaterial::Glass | Popover | Sidebar | Backdrop)`; for refracting lens
optics use `rune_fx::Fx::lens(LensParams { .. })` in an `El::effect(mark).effect_backdrop(true)` slot
with a `Compositor`. Full design rules, parameter tables, performance and review checklist:
[`liquid-glass.md`](liquid-glass.md). Working references: `examples/frosted-bar`,
`examples/glass-card`, `examples/lab` (Lens), `examples/showreel`.

## 15. Headless test in your app

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use rune::{Env, Runtime};

    #[test]
    fn tap_flips_switch() {
        let env = Env { system_dark: true, scale: 2.0 };
        let mut rt = Runtime::new(State::default(), view, (320.0, 200.0), env);
        rt.frame(0.0);
        let (x, y) = rt.find("switch").unwrap();
        rt.pointer_down(x, y);
        rt.pointer_up(x, y);
        rt.frame(1.0 / 60.0);
        assert!(rt.state.on);
    }
}
```

For full-app tests (with `on_ready`, `poll`, `Latest`) use
`App::headless_runtime_with_on_ready(size, Env::new(dark, scale))` as in `examples/react-port/tests/port.rs`.
Prefer asserting on `rt.accessibility_json()` (role/name/key/states) plus `rt.find`/`rt.presented`.
