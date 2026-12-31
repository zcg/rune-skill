# Rune headless verification & testing

> **Source first:** docs can lag the fast-moving `dev` branch. If anything here disagrees with
> `<RUNE_ROOT>/crates/**` or a compiled example, trust the source and
> `examples-catalog.md`; `<RUNE_ROOT>` is your resolved Rune checkout (see `SKILL.md`). Run
> `scripts/verify-skill.sh` after upstream moves.

Source of truth: `crates/rune/README.md` ("Agent tooling", "Headless input scripts", "Recording
clips", "Accessibility"), `examples/README.md`, `REACT.md`, `examples/react-port/tests/port.rs`.

Headless runs use the real renderer, layout, and text engines on a **deterministic virtual clock**
with no display server. Debug builds include the headless CLI automatically; release/perf builds need
`features = ["tooling"]` (and `features = ["keys-overlay"]` for `--keys`/`--pointer`).

## CLI flags (`rune::run` / `App::run` / `rune::run_windows` binaries)

```sh
S=target/debug/my-app
$S --list-scenes                                  # list AppSpec.scenes
$S --list-scenes --json
$S --snap out.png [--scene light] [--at 0.4] [--settle] [--size 620x520] [--scale 2]
$S --tree tree.json [--settle]                    # elements, layout/drawn rects, styles, a11y tree
$S --script script.json --frames 24 --every 3 --strip strip.png
$S --script script.json --video demo.mp4 [--fps 120] [--keys] [--pointer]
$S --trace run.jsonl                              # frame-by-frame motion trace (scripts/motion-audit)
$S --window KEY --list-windows                    # select a secondary window/overlay
$S --playground [STORY_ID]                        # story browser; --stage-only for stage capture
$S --realtime                                     # run on_ready once after the first frame in headless CLI
$S --html out.html                                # static HTML snapshot
```

Key details:

- `--scene NAME` runs the matching `AppSpec.scenes` mutator on initial state.
- `--at SECS` advances the virtual clock; `--settle` steps until animations settle.
- `--tree` element JSON includes optional `effectiveFill` (resolved fill hex before element opacity)
  and `outline` (`{ color, width, offset }` in logical points for the active visible focus ring or
  `El::outline`), omitted when absent.
- `--crop KEY` crops `--video`, `--out`, `--strip` to the element's laid-out rect at the first
  captured frame; pixels outside the window are transparent black.
- **Subtree capture in apps:** `Tx::capture_el(key, |s, frame| ..)` / `Tx::capture_el_with(..)`
  captures a keyed element synchronously (CPU or GPU path) without the headless CLI; frame hooks:
  `App::on_frame_drawn`, `on_frame_encoded`, `on_frame_presented`, `on_frame_stage`.
- `--script` replays a JSON array (or `{"events": [...]}`) of timestamped steps against the virtual
  clock. `--frames N --every K` dumps every K-th frame; `--strip out.png` tiles them into one image.
- Recording extras (experimental, `FlagSpec::experimental`): `--stage-only`, `--seekable`,
  `--video-fps N`, `--until-idle SECS`, `--max-duration SECS`, `--clip-out clip.json`,
  `--json`, `--list-stories`, `--start SECS`.
- `--until-idle SECS` waits for uninterrupted rest after all script events/wakes; idle-stop defaults
  to a 30 s cap. `--seekable` makes every H.264/VP9 frame a keyframe; `--video-fps` sets container
  rate while virtual time still advances by `1/fps` (240/60 = 4× slow motion, no duplicate frames).
- `--clip-out` writes scene/story/variant, point+pixel sizes, crop, rates, frames written, playback
  duration, script marks, final idle span, animation-frame count, CPU-time p50/p95.
- `--hot-control control.json` + `--snap-on-patch out.png` drive a headless live loop under
  `rune dev`: JSON commands `tap`, `scroll`, `pause`, `step`; each patch emits fresh PNG + tree.

## Headless input scripts (`--script FILE.json`)

```json
[
  {"t": 0.10, "type": "tap", "key": "body-editor"},
  {"t": 0.25, "type": "type", "text": "hello", "every": 0.02},
  {"t": 0.50, "type": "key", "name": "s", "cmd": true},
  {"t": 0.70, "type": "wheel", "key": "list", "dy": 240.0}
]
```

- Step types include `tap`, `click`, `drag`, `wheel`, `scroll`, `key`, `key-up`, `type`, and
  `{"t": .., "focus_key": "body-editor"}` (focus directly without a pointer click).
- **`type` sends characters to whatever currently has focus** — unlike pointer steps it does not
  focus a `"key"` target; a `"key"` field on `type` is ignored. Focus first with `tap`/`focus_key`.
- **Waiting for elements (`wait_s`):** add `"wait_s": N` to any keyed step (`tap`, `move`, `wheel`,
  `drag`, `scroll`, `focus_key`, `drag_files`/`drop_files`) to wait up to N seconds for that element
  to mount before running the step; `{"t": 0.5, "type": "wait", "key": "later", "wait_s": 5.0}`
  waits without sending input. Omitted `"type"` defaults to `tap`.
- **Drag/drop scripts:** `drag_files` / `drop_files` steps feed OS file-drop flows (see
  `examples/drop-files/scripts/drop.json`).
- Modifier flags on `key`, `key-up`, `wheel`: `cmd` = cross-platform primary (Cmd on macOS/iOS, Ctrl
  on Linux/Windows; dispatches `Key::Command` for single-byte ASCII names), `ctrl` = physical
  Control only, `shift`, `alt`, `logo` = physical Super/Win/Cmd. On Linux/Windows use `"cmd": true`
  (not `"ctrl"`) to exercise primary shortcuts like Ctrl+S.

## Headless integration tests (`cargo test`, no display)

Two styles, both in-repo examples:

### 1. Minimal `Runtime::new` (like `examples/hello` / `rune new` scaffold)

```rust
use rune::{Env, Runtime};

let env = Env { system_dark: true, scale: 2.0 };
let mut rt = Runtime::new(State::default(), view, (320.0, 200.0), env);
rt.frame(0.0);
let knob_x = |rt: &Runtime<State>| rt.presented("knob").unwrap().0[0];
let off = knob_x(&rt);

let (x, y) = rt.find("switch").unwrap();
rt.pointer_down(x, y);
rt.pointer_up(x, y);
for _ in 0..6 { rt.frame(1.0 / 60.0); }
assert!(rt.state.on);
let mid = knob_x(&rt);
for _ in 0..60 { rt.frame(1.0 / 60.0); }
let on = knob_x(&rt);
assert!(off < mid && mid < on, "knob travels: {off} -> {mid} -> {on}");
assert!((on - off - 16.0).abs() < 0.01);
```

### 2. Full-app `App::headless_runtime` (like `examples/react-port/tests/port.rs`)

```rust
use rune::{Env, Key, KeyEvent, Runtime};
use rune::memo::MemoVerifyMode;
use rune::rune_json::Value;

let mut rt = app_with_delay(Duration::ZERO)
    .headless_runtime_with_on_ready((920.0, 620.0), Env::new(true, 1.0));
rt.verify_memos(MemoVerifyMode::STRICT);      // catch stale memo subtrees
rt.frame(0.0);
rt.click("filter");                           // press by key
for ch in "audit".chars() {
    rt.key(KeyEvent::from(Key::Text(ch.to_string())));
    rt.frame(1.0 / 60.0);
}
rt.update(|s, tx| tx.focus("item-1", true));  // mutate state / queue Tx
rt.frame(1.0 / 60.0);
rt.key(KeyEvent::from(Key::Down));
rt.frame(1.0 / 60.0);
let tree: Value = rt.accessibility_json();    // inspect by key/role/name/states
assert!(rt.duplicate_keys().is_empty());
assert!(rt.stale_memo_reuses().is_empty());
```

Useful `Runtime<S>` methods (confirm in `crates/rune-runtime/src/runtime/api/` or `docs/api-index.md`):
`frame(dt)`, `find(key) -> Option<(f32, f32)>`, `click(key)`, `pointer_down/up(x, y)`, `key(KeyEvent)`,
`presented(key) -> Option<[f32; 4]>` (painted rect), `update(|s, tx| ..)`, `state`,
`accessibility_json()`, `a11y_json()`, `accessibility_action(key, action)`, `help_regions()`,
`duplicate_keys()`, `stale_memo_reuses()`, `verify_memos(MemoVerifyMode::STRICT)`,
`strict_keys(true)`, `set_paint_keep_strict(true)`, `notify_clock_change()`,
`auth_session()`, `resolve_auth_session(AuthResult)`, `payment()`, `resolve_payment(PaymentResult)`
(headless answers for `Tx::open_auth*` / `Tx::pay`).
`App::headless_runtime(size, env)` skips `on_ready` by default; `headless_runtime_with_on_ready`
runs it after frame 1. CLI `--realtime` does the same.

### Accessibility assertions (Testing Library style)

`rt.accessibility_json()` returns a `rune::rune_json::Value` tree; find nodes by `key`, assert on
`role`, `name`, `description`, `states` (`focused`, `selected`, `modal`, `invalid`, `live-assertive`,
...). Check modal focus return (Escape closes + trigger focused), validation announcements (a
`status` node with the message and `live-assertive`), listbox arrow navigation
(`focus_group()` + `focus_follows()`), and duplicate/stale memo guards. `El::role`, `.label`, `.key`
are the semantic defaults; icon-only buttons need `.label(..)` or `.help(..)`.

### Visual verification

- Render `--snap` PNGs and **inspect the image yourself** (attach/read it); compare scenes/states
  (default, hover/pressed/disabled story states, light/dark, scale 2×).
- Use `--tree` JSON to check layout rects, drawn rects, styles, and a11y nodes when a pixel looks
  off; use `--strip` / `--video` for motion and `--trace` for frame-by-frame motion auditing.
- Golden a11y tests in `rune-kit` update with `RUNE_BLESS=1`.

## Debug checklist when an app renders wrong

1. **Nothing visible:** root missing `.w_full().h_full()` or `.fill(..)`; a `.grow()` scroll in an
   auto-height column collapsed to 0 (bound height + `.min_h(0.0)`); text not `.wrap()`ed and
   overflowing; `.hidden(true)` left on; fill same colour as background.
2. **Alignment off:** check `items_center` vs `justify_center` axis (table above); wrapper stretching
   and pinning a child to the top/start; missing `.self_center()` / `.h_fit()`; `.align()` on a
   container (no effect).
3. **Interaction dead:** element not `.focusable(true)` / missing `.role("button")`; duplicate keys
   (`rt.duplicate_keys()`); a modal/inert boundary blocking hits; handler on a child while parent
   `inert`; `pointer_events`/overlay covering it.
4. **Text input issues:** `type` script without focus; Return submits unless
   `.return_inserts_newline(true)`; `.on_key` skipped while field focused (use `.on_key_preview`);
   field state lost when element unmounted (use `.hidden(true)`).
5. **Stale UI:** `memo` missing dependency (`rt.verify_memos`), `poll` not returning `true` when
   state changed, missing `tx.wake_after`/`Latest` waker, or reading `cx.window_layout` in `view`.
6. **Build/runtime flags:** headless flags absent in release (enable `tooling`); `--keys`/`--pointer`
   need `keys-overlay`; web builds need bundled fonts for symbol glyphs.
