# Liquid Glass in Rune: design + implementation guide

> Goal: build interfaces that match Apple's Liquid Glass feel — translucent, refracting chrome that
> floats *above* content, stays legible, moves like a physical material, and still feels native on
> every platform. This is a design guide plus the verified Rune mechanics behind it.
>
> **Source first:** verify every API name in `<RUNE_ROOT>/docs/api-index.md` and read the compiled
> references: `<RUNE_ROOT>/examples/lab/src/gfx/scenes/layers.rs` (Lens), `examples/showreel/src/scenes/tabs.rs`
> (lens selection pill), `examples/frosted-bar` (in-window backdrop blur), `examples/glass-card` and
> `examples/glass-panel` (system materials). Run `scripts/verify-skill.sh` after upstream moves.

## 1. What makes it read as "Apple Liquid Glass"

Apple's Liquid Glass is **chrome, not content**. It is a single functional layer for navigation and
controls that floats above the content, bends light at its edges, catches a specular rim, casts a
soft shadow, and adapts to light/dark and to accessibility settings. Copying the shader alone gets
the look wrong; the feel comes from the rules below.

### Design rules (non-negotiable)

1. **Chrome only.** Glass for toolbars, tab bars, sidebars, floating pills, popovers/menus, HUD
   chips and selection indicators that float over content. Never for long-form text, lists, forms,
   or large content cards. If the content is the message, it gets a solid surface.
2. **One glass layer at a time.** Do not stack glass on glass or scatter many glass blobs. Group
   related controls into **one** bar/surface. A view has one dominant chrome surface; everything
   else is flat or solid.
3. **Restraint and hierarchy.** Default to *Regular* glass (frosted, adaptive, always legible);
   *Clear* glass (more transparent, stronger refraction) only over media/imagery, with dimming or a
   veil fallback when text sits on top. If everything glows, nothing is special.
4. **Legibility beats translucency.** Test the glass over the busiest and lightest/darkest
   backdrop it can pass over. If text contrast drops, add veil/tint, raise frost, or make that
   surface solid. Small text (≤ 12 pt) should not sit directly on clear glass.
5. **Concentric, continuous geometry.** Outer radius and inner control radius are concentric:
   `inner = outer − inset`. Use `El::continuous_corners()` (Rune applies it automatically to
   `SystemMaterial::Glass`). Pills use `radius = height / 2`; cards 16–28 pt; avoid mixed radii.
6. **Consistent light.** One light direction for the whole app (default `light_angle` ≈ −2.09 rad,
   upper-left). Rims highlight the lit arc; shadows fall soft and low (`El::shadow`, CSS blur
   radius = `2σ`). Never flip the light per element; don't give glass a hard 1 px dark border.
7. **Material motion, not fades.** Glass *materialises* by lensing/presence (`LensParams::presence`
   ramps refraction, rim and shadow together) rather than fading opacity. Selection moves with
   matched geometry (`El::matched`), drags track 1:1, releases hand off velocity to a spring,
   interactions are interruptible. Use `Spring`/motion tokens; never lock input during transitions.
8. **Immediate feedback.** Highlight on pointer-down (`El::press_scale`, `El::hover_fill`,
   `El::press_fill`), not on release. Hover/press visuals should be paint-only (no `view` rebuild).
9. **Semantic tint, not decoration.** Tint conveys meaning (selection, accent, destructive) and is
   subtle. Dark themes use a dark veil (`tint 0x18181b`, `veil 0.35–0.6`); light themes use a light
   veil. Keep the neutral base neutral.
10. **Adapt to the platform and the person.**
    - Prefer native system material where the OS has one (`SystemMaterial::Glass` on macOS 26+,
      `Backdrop`/Acrylic on Windows 11, Wayland blur, `Sidebar`/`Popover` vibrancy). It inherits
      system tuning and matches native apps.
    - Honour **Reduce Transparency** (`Cx::system_reduced_transparency()`): drop blur/refraction to a
      solid translucent fill with the same geometry and content. `El::backdrop_blur` already skips
      blur and draws fill/border/children; give custom lens/effect slots an `El::effect_fallback`
      colour.
    - Honour **Reduce Motion** (`Cx::is_reduced_motion()`): replace travel/morph with a short fade
      or snap; keep the material's state change visible.
    - Keep hit targets generous (≥ 44 pt touch, ≥ 28 pt desktop) and label icon-only controls
      (`.label(..)` or `.help(..)`).

### Anti-patterns (what makes it feel cheap or wrong)

- Full-window glass / glass backgrounds behind body text; glass inside glass; glass cards in a
  glass list; every button a separate glass pill.
- Opaque fills on a node that asks for `El::system_material` — on Windows/Wayland an opaque fill
  wins and **no material is requested**; on macOS it hides the material. Keep fill absent or use
  alpha < 1.
- Huge `frost_sigma` on a full-window slot that is covered by opaque panels (wastes a backdrop copy
  and blur pyramid every frame); blur only the chrome area.
- Animating `frost`, `sigma`, or lens parameters per frame through `view` rebuilds; animate live
  values / presence instead.
- Ignoring dark mode, busy photo backdrops, or system Reduce Transparency.
- More native materials than the window cap (default 4, `App::max_native_materials` up to 64) —
  overflow nodes silently fall back to their plain tint/fill.

## 2. Three implementation tiers in Rune (pick the lightest that delivers the look)

| Tier | Use when | Mechanism | Platform behaviour |
| --- | --- | --- | --- |
| **1. OS material** | Native-feeling window chrome: sidebars, toolbars, popovers, floating panels; macOS 26 target | `El::system_material(SystemMaterial::Glass \| Popover \| Sidebar \| Backdrop)` / `system_material_with(material, MaterialParams)`; whole-window `App::window_backdrop(WindowBackdrop::{Mica, MicaAlt, Acrylic, Blur})` | macOS `NSGlassEffectView`/`NSVisualEffectView`; Windows 11 Acrylic (`windows-system-material`); Wayland blur; tint fallback elsewhere |
| **2. In-window frost** | Cross-platform glass over Rune-drawn content; toolbars, pills, HUDs, media overlays; the workhorse | `El::backdrop_blur(BackdropBlur::new(sigma).saturate(..).contrast(..).brightness(..))` + translucent `.fill(..)` + `El::border_gradient` + `El::shadow` + `El::continuous_corners` | Identical everywhere Rune renders (GPU); CPU/software fallback draws fill only; skips blur under Reduce Transparency |
| **3. Refractive optics** | Hero Liquid Glass: edge refraction, chromatic dispersion, specular rim, gooey union/morph, shockwaves — like `examples/lab` / `examples/showreel` | `rune_fx::Fx::lens(LensParams { .. }).on(shape)` composited in an `El::effect(mark).effect_backdrop(true)` slot via a `Compositor<S>` (see `examples/lab/src/gfx`, `examples/showreel/src/gfx.rs`) | Custom GPU pass on native GPU backends; provide `El::effect_fallback` + border for CPU/web fallbacks |

Rule of thumb: **start at Tier 1** if you ship on macOS and want native chrome; use **Tier 2** for
custom/cross-platform chrome (it already looks like Liquid Glass when tuned well); escalate to
**Tier 3** only for a small number of hero surfaces (selection pill, floating controls, lens) where
bending the backdrop is the point.

### Tier 1 — system materials

```rust
use rune::{Color, El, MaterialParams, SystemMaterial, el};

// Native glass pill: leave fill absent (or alpha < 1) so the material is visible.
let pill = el()
    .key("control-pill")
    .size(240.0, 52.0)
    .radius(26.0)
    .system_material(SystemMaterial::Glass);

// Per-element tuning (ignored where the platform cannot honour it).
let vibrant = el()
    .size(240.0, 44.0).radius(22.0)
    .system_material_with(
        SystemMaterial::Glass,
        MaterialParams::new()
            .luminosity_opacity(0.65)
            .tint_opacity(0.08)
            .saturation(1.6),
    );

// Whole-window backdrop where the OS supports it (Windows 11 / Wayland); call on the App builder.
let app = App::new(spec)
    .max_native_materials(8)          // default 4; clamped to 64
    .window_backdrop(rune::WindowBackdrop::Acrylic);
```

- `SystemMaterial`: `Glass` (macOS 26 Liquid Glass, continuous corners), `Popover`, `Sidebar`,
  `Backdrop` (tunable blur with `MaterialParams::{tint, tint_opacity, saturation, blur, brightness,
  lift, highlights, shadows, fade_x, fade_y, macos_material}`; macOS `CABackdropLayer`, Windows 11
  chromatic Acrylic).
- **Fill rules (Windows 11 & Wayland):** no fill → material alone; alpha < 1 → fill tints the live
  blur; opaque fill (alpha ≥ 1) → material is **not requested**. On macOS/unsupported targets the
  element falls back to a tinted surface; always set a sensible translucent fallback fill so the
  surface still reads as a panel where the OS has no material.
- Keep a window's native material count at or below `App::max_native_materials` (4 by default). Do
  not use one material view per list row; use one per chrome region.
- `WindowBackdrop::{Mica, MicaAlt, Acrylic, Blur}` is whole-window; query support with
  `Cx::window_backdrop_supported(..)` / actually active `Cx::window_backdrop()`, switch at runtime
  with `Tx::set_window_backdrop(..)`.

### Tier 2 — in-window frosted glass (cross-platform)

```rust
use rune::{BackdropBlur, Color, el};

let bar = el()
    .w_full().h(56.0)
    .px(20.0)                             // horizontal visual inset
    .radius(28.0)
    .continuous_corners()
    // sigma is Gaussian std-dev in points; colour matrix lifts vibrancy before the fill
    .backdrop_blur(BackdropBlur::new(18.0).saturate(1.6).contrast(1.05).brightness(1.02))
    .fill(Color::WHITE.alpha(0.14))        // light theme tint (dark: BLACK.alpha(0.35))
    .border_gradient(1.0, Color::WHITE.alpha(0.35), Color::WHITE.alpha(0.08))
    .shadow(8.0, 24.0, Color::BLACK.alpha(0.18));
```

- `sigma` recommendations: compact pill/chip 8–12 pt; toolbar/tab bar 16–24 pt; large floating
  panel 24–32 pt; beyond ~78 pt at 2× visibly stops growing. `BackdropBlur::new(0.0)` is a no-op
  and discards colour matrices.
- Colour matrix: `.saturate(1.4–1.8)` makes a blurred photo stay alive; `.contrast(1.03–1.08)` and
  small `.brightness` restore punch. Do not do heavy matrix work just for decoration.
- Fill alpha for legibility: light theme 0.10–0.30 white; dark theme 0.25–0.45 black; add a
  `veil`-like solid base colour only where text needs it. Never `alpha: 1.0` on a glass surface.
- Rim + shadow: 1 pt gradient border (brighter at top, fading downward) and a soft shadow
  (`blur = 2σ`). Avoid solid 1 pt outlines; glass edges catch light, they aren't drawn.
- `backdrop_blur` blurs only what is already drawn behind the element in the same window, inside
  its rounded/continuous corners. Inside an ancestor that draws as one layer (opacity < 1, blur,
  cache, rotation), the backdrop is limited to that layer's drawn-so-far — matching CSS's backdrop
  root. Blurred elements must be scoped to the bar, not the window.
- For text on top of a blurred bar, render it as a sibling/child above the glass node; keep the
  blur node purely visual.
- For a media-hero "clear" look, lower `sigma` (4–10 pt) and fill alpha (0.06–0.12), add a
  bottom-up gradient/veil behind text, and provide a solid variant under reduced transparency.

### Tier 3 — refractive Liquid Glass (`rune_fx::Fx::lens`)

`LensParams` (defaults in the table) drives a thin-surface optical model: superellipse bevel bending
(`bevel`, `depth`), per-channel dispersion, magnification, fresnel sky rim, specular lit arc + counter
line, soft drop shadow, optional wide frosted pyramid (`frost`, `frost_sigma`), body tint/veil, and
smooth-union with a `second` shape (gooey merge, `morph`).

| Field | Default | Product meaning |
| --- | --- | --- |
| `bevel` | 14.0 | curvature width at the edge (larger = rounder glass, softer bend) |
| `depth` | 16.0 | optical thickness / refraction strength |
| `dispersion` | 0.14 | chromatic split at the rim (0.10–0.18 tasteful; > 0.25 rainbow-like) |
| `magnification` | 1.04 | centre magnify (1.02–1.06 subtle) |
| `presence` | 1.0 | 0→1 materialises by lensing/rim/shadow together; animate this instead of opacity |
| `frost` / `frost_sigma` | 0.0 / 18.0 | wide frosted backdrop (Regular glass: 0.8–1.0 × 18–30 pt) |
| `shadow` | 0.35 | soft drop shadow strength |
| `rim` | 1.6 | specular arc intensity |
| `light_angle` | −2.09 | light direction in radians; keep one per app |
| `tint`, `tint_amount`, `veil` | white, 0.0, 0.0 | multiplicative tint / body mix toward `tint`; `veil` 0.35–0.6 keeps dark floating text legible |
| `second`, `union_k`, `morph` | None, 22.0, 0.0 | smooth-union a second shape (pointer droplet, gooey morph) |

Recipes:

- **Regular floating bar / pill:** `LensParams { frost: 0.9, frost_sigma: 20.0, veil: 0.45, tint:
  rgb(0x18181b) (dark) / rgb(0xf5f5f7) (light), bevel: 16.0, depth: 18.0, dispersion: 0.12,
  magnification: 1.03, ..Default::default() }` on a capsule shape.
- **Clear over media:** `frost: 0.0–0.25`, `veil: 0.15–0.3`, `dispersion: 0.16`, `bevel: 12.0`;
  place a gradient scrim behind text and a solid fallback.
- **Selection pill / lens:** capsule shape, `second: Some(Shape::circle(..))` + `union_k: 22–26`
  for a gooey drag carry; animate `morph` or shape position with a spring; `presence` for
  appear/disappear. See `examples/lab/src/gfx/scenes/layers.rs` and
  `examples/showreel/src/scenes/tabs.rs`.
- **Motion & light:** springs, not tweens, for drag/throw; `light_angle` shared across all
  surfaces; `presence` ramps, never fade-only.

**Wiring a lens in an app:** `Fx::lens(..).on(shape)` is an `FxLayer` drawn by a `Compositor<S>`.
Build the slot in the view with an effect mark and ask for a backdrop copy:

```rust
use rune::{Color, effect};

let lens_slot = effect(7)                 // mark 7 = your compositor's lens
    .absolute(x, y).size(w, h).radius(h * 0.5)
    .effect_backdrop(true)                 // compositor receives EffectSite::backdrop
    .effect_data([x, y, radius, frost])    // up to four floats handed to the compositor
    .effect_fallback(Color::WHITE.alpha(0.18))      // CPU / web / no-compositor fallback
    .effect_fallback_border(1.0, Color::WHITE.alpha(0.35));
```

- `El::effect_backdrop_bounded(true)` (or `El::effect_backdrop_rect([x, y, w, h])`) limits the
  backdrop copy + scissor to the slot plus `El::effect_bleed(pt)` — use it whenever the shader only
  reads near its own rect. `El::effect_backdrop_coalesce(true)` lets adjacent bounded slots share a
  pass split.
- The compositor (see `examples/lab/src/gfx.rs` and `examples/showreel/src/gfx.rs`) reads effect
  slots from the painted instances (`KIND_EFFECT`), builds `FxLayer`s with
  `Fx::lens(LensParams { .. }).on(Shape::rounded(..))`, prepares with `FxRenderer::prepare_with_slots`
  and draws via `FxRenderer::draw_layer`. Attach with `App::compositor(Gfx::default())` (stateful)
  or `App::effect_compositor(..)` (state-free). Keep a fallback path for CPU-only targets.
- Cost: each unbounded backdrop slot copies the render target. Keep lens slots few and small; prefer
  bounded copies; don't keep compositing when idle (`Compositor::animating()` must return false when
  nothing moves, or stop requesting frames once settled).

## 3. Choosing and combining tiers

| Situation | Recommendation |
| --- | --- |
| macOS-first native app, sidebar + toolbar + popovers | Tier 1 (`Sidebar`, `Popover`, `Glass`); tune `MaterialParams` only if needed |
| Cross-platform app with custom floating chrome | Tier 2 (`backdrop_blur` + tint + gradient rim + shadow); system-independent look |
| Window with a real photo/video behind chrome | Tier 2 Clear variant with scrim, or Tier 1 `Glass` where available |
| Hero interaction: tab selection drop, draggable lens, control-center morph | Tier 3 lens on 1–3 small slots; Tier 2 for the rest |
| Popover/menu over in-window content (`rune-kit` overlays) | Kit overlay surfaces (`PopupBackdrop::frosted`) or Tier 2; native Tier 1 for top-level panels |
| Text-heavy cards, settings groups, forms, lists | **No glass** — solid surfaces with normal borders |

Mixing tiers in one view is fine when hierarchy is clear: native window backdrop, one Tier 2
floating bar, one Tier 3 selection lens. Never mix two different glass "materials" side by side in
the same group (different sigma/tint/rim reads as a bug).

## 4. Performance & platform checklist

- **Pre-warm blur pipelines:** `App::prewarm_effects(PrewarmEffects::BACKDROP_BLUR)` compiles the
  plain and filtered backdrop-blur pipelines off-thread before first use. Add
  `PrewarmEffects::ISOLATION` if the app uses group opacity/blur layers.
- **Batching:** `App::backdrop_blur_batching(BackdropBlurBatching::{Exact, Auto, ElementBounds})`.
  Default `Exact` preserves painter order; `ElementBounds` merges adjacent sibling glass controls
  into one pass split; `Auto` uses it only on mobile tile GPUs.
- **Blur policy:** `App::blur_policy(BlurPolicy::{Always, Auto, Disabled})`. `Auto` disables blur
  passes on CPU/software/GL tiers and when OS Reduce Transparency is active. `Cx::blur_allowed()`
  tells the view what will actually draw; `Cx::system_reduced_transparency()` tells you to replace
  the material with a solid surface.
- **Memory:** the backdrop copy + Rgba16Float pyramid are released to zero bytes at idle rest and
  recreated lazily; keep blur areas tight (chrome only) so idle cost stays low.
- **Do not animate blur parameters via `view`:** tune glass static values; animate position,
  presence, morph, and live bindings (`El::live_offset`) with `Tx::live_only()`.
- **Feature gating (lean builds):** Tier 2 blur and Tier 3 lens need `rune` feature
  `layer-effects` (off -> blur/shadows/masks/transforms draw flat, warn once); Tier 1 native
  materials need `desktop-shell` (Windows 11 Acrylic also `windows-system-material`; macOS
  `SystemMaterial::Backdrop` needs opt-in `macos-backdrop`, a private-API feature that falls back
  to `Popover`). Full feature trimming: `references/lean-builds-and-features.md`.
- **Native material caps:** default 4 per window (`App::max_native_materials` up to 64); overflow
  falls back to tint. Never allocate materials per list row.
- **Reduced Motion:** for the lens/selection pill, drop the travel/morph to a short fade while
  keeping the material visible; `Cx::is_reduced_motion()` / `cx.reduced_motion(bool)` overrides.
- **Headless checks:** snap light + dark, `--scale 2`, at `--size` representative of small and wide
  layouts; test with a bright, a dark, and a high-frequency backdrop. Inspect `--tree` JSON
  (`backdropBlur` on blurred nodes, a11y names). For tests override `cx.reduced_motion(true)` and
  render the reduced-transparency fallback.

## 5. Review checklist (use before calling a glass UI done)

- [ ] Glass appears only on chrome/floating controls; content surfaces are solid.
- [ ] One primary glass surface per view; no glass-on-glass; controls grouped.
- [ ] Regular (frosted) by default; Clear only over media with scrim; text contrast verified on
      light/dark/busy backdrops (raise veil/frost or go solid if weak).
- [ ] Concentric continuous corners; pill radius = half height; hairline gradient rim + soft shadow.
- [ ] One light direction across all surfaces; consistent tint semantics.
- [ ] Material animates by lensing/presence/matched flight; drags track 1:1, springs retarget from
      velocity, press feedback is instant and paint-only.
- [ ] Light/dark parity; Reduce Transparency -> solid translucent fallback; Reduce Motion -> fade.
- [ ] Native materials within window cap; fallback fill present where OS material is unavailable.
- [ ] Blur scoped to chrome; pipelines prewarmed; batching/blur policy set; no per-frame view
      rebuilds for glass values; idle window stops drawing.
- [ ] Icon-only controls labelled; hit targets ≥ 28 pt desktop / 44 pt touch; focus ring visible on
      glass.
