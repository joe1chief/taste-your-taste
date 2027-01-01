---
name: bleed-design
description: Design and recreate high-craft graphic design (posters, multi-image composites, sports graphics, double exposures, editorial covers, album art, landing pages, and app UI) in Bleed via its agent RPC / MCP API. Use whenever creating, editing, masking, rotoing, compositing, or recreating a design in Bleed, especially from a visual reference.
---

# Designing & Recreating in Bleed

A disciplined, repeatable workflow for producing print-, agency-, and museum-grade `.bleed` files through Bleed's RPC/MCP API (**483 RPC commands, 105 document MCP tools**, plus **7 project tools** — 112 total — on `/mcp` and `bleed mcp`). Every command and parameter below matches `pkg/agent/{rpc,rpc_parity,rpc_pro,rpc_roto,rpc_rules}.blood`. When in doubt about a live build's surface, call `agent.commands` with `{ "namespace": "mask" }` (or `agent.schema` with `{"command":"vector.construct"}` or `{"commands":["node.create","node.update"]}`; `cmd` and `cmds` also work).

## Connecting

- **Universal MCP (add once):**
  ```json
  {
    "mcpServers": {
      "bleed": {
        "type": "http",
        "url": "https://bleed.build/mcp"
      }
    }
  }
  ```
  Call `project_connect` with a `bdp_...` code from **Agents → Connect agent**, or `project_create` for a one-click link to a new file. To pair a browser once across sessions, pass a `bdk_...` key via `Authorization: Bearer bdk_...`.
- **Local CLI:** `bleed exec --file doc.bleed <cmd> @params.json` reads a JSON object from a regular file. Use `-` for stdin. Both accept up to 64 MiB and also work with `--dir`.
- **Local headless MCP:** run `bleed mcp` to create and edit `.bleed` files or project folders with no browser open. It renders real-font/WebGPU previews when Chrome is installed, uses end-to-end encrypted RPC when connecting with a `bdp_...` code, and shares to `bleed.build` via `#s=`, encrypted burn-after-read `#drop=`, or live encrypted `#room=`.
- **Project tools (on `/mcp` and `bleed mcp`):** `project_create`, `project_open`, `project_list`, `project_connect`, `project_share`, `project_status`, `project_disconnect`.
- **Direct per-file endpoint (still supported):** `https://bleed.build/agent/SESSION/mcp` and `POST https://bleed.build/agent/SESSION/rpc` with `Authorization: Bearer bdp_...` (for a `Connect agent` code; local `bleed mcp --code` keeps the encryption key on your machine). Sessions grant read, comment, or edit access for 15 minutes to 24 hours (default 4 hours).

## 0. Hard Rules

1. **Never paste the reference image into the document.** Recreate every layer from scratch using real editable text, vectors, shaders, adjustments, and independently sourced photos.
2. **Never fake a photograph with cartoon SVGs.** Source real, high-resolution, watermark-free photos (local files or open APIs) and visually inspect every candidate before placing it.
3. **Turns are optional and group edits into one undo.** Call `agent.turn_begin` / `agent.turn_end` when you want a multi-step pass to undo as a single step. Default rule mode is `Warn` (non-blocking; edits are kept). Edits only block or roll back on lint failures when the user opts into `Strict` mode.
4. **Always inspect what you rendered.** Call `render.png` after visual edits (it also refreshes the bitmap lint cache and clears `unreviewed-turn`), and inspect mask edges at 3–4× zoom with `render.rect`.
5. **Use exact kebab-case tags** for `blend` and `adjust.add` `kind` (unknown `adjust.add` `kind` is rejected with an error; unknown `blend` silently falls back to `normal`).

---

## 1. Decompose Before Creating

Study the reference visually and write a compact layer plan **before** sending your first `node.create`:

- **Canvas & genre:** exact `w × h` (px) and target genre (`editorial`, `social-og`, `photo`, `landing`, `dashboard`, `app-ui`, `mobile`, `icon`). Name the root frame with a clear genre token (e.g. `Poster — Olivetti 1966`, `Cover — Editorial`, `Landing Hero`, `Dashboard UI`) so the frame-genre auto-classifier picks the right rule profile (`poster|editorial|magazine|print|flyer` → `editorial`; `og|social|cover|banner` → `social-og`; `landing|hero|site` → `landing`; `dash|analytics|metrics` → `dashboard`; `app|ui|desktop` → `app-ui`; `mobile|iphone|screen` → `mobile`).
- **Palette (hex):** dominant background/paper, 1–2 primary inks, accent(s), neutral temperature (keep neutrals consistently warm **or** cool unless intentionally contrasted).
- **Typography:** display, body, and mono roles; exact weight (no faux bold/italic), tracking (`letter_spacing` + `letter_spacing_pct: true`), leading (`line_height` + `line_height_pct: true`), alignment, and `open_type: "tnum"` on numeric columns/dates/KPIs.
- **Photos to source & mask strategy:** what each photo depicts, target pixel size (≥ 1×, ideally 1.5–2× placed size), and which masking method fits (subject/object segmentation, Bézier vector/path mask, magnetic/quick select, luminance mask, or blend mode).
- **Depth planes (bottom → top):**
  1. Background fill / paper / procedural shader / graded backdrop photo
  2. Large geometric blocks, secondary ghosted photo, or atmospheric backdrop
  3. Giant display type (behind subject — solid, gradient-filled, or hollow stroked)
  4. **Roto'd / masked foreground subject** (overlapping the display type!)
  5. Contact shadow / rim-light / color-integration / foreground FX layers
  6. Secondary typography, grid lines, metadata, badges, credits
  7. Unified grading (adjustments / 3D LUT) + subtle `paper_texture` / real texture photo / grain / halftone overlay
- **Blend modes & adjustments:** plan exact `blend` and `adjust.add` stacks per plane so lighting and color temperature match across every sourced asset.

---

## 2. Source Real Photos

Never draw a person, athlete, car, shoe, flower, instrument, or building out of basic SVG primitives, and never download watermarked stock (Shutterstock, Getty, iStock, Alamy, 123RF, Dreamstime).

- **Open photo APIs (no API key required):**
  - Wikimedia Commons: `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=<q>&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1600&format=json` (retry once on `cirrussearch-too-busy-error`).
  - Openverse: `https://api.openverse.org/v1/images/?q=<q>&page_size=12`
  - Unsplash / Pexels / Envato if available in your environment.
- **Verify before placing:** check dimensions (≥ 1× placed box; avoid `< 800 px` for hero subjects), inspect the image visually for watermarks, angle, and lighting direction.
- **Upload & place via RPC:**
  ```json
  { "cmd": "asset.put_base64", "params": { "data": "<base64>", "name": "subject.jpg", "mime": "image/jpeg", "place": true, "parent": "<frame_id>", "x": 100, "y": 200, "scale_mode": "fill" } }
  ```
  Or attach an existing asset hash to any shape with `style.set_image_fill`:
  `{ "id": "<node_id>", "asset_hash": "<sha256>", "scale_mode": "fill", "crop": ..., "adjust": { "exposure": 0, "contrast": 0, "saturation": 0, "temperature": 0, "tint": 0, "highlights": 0, "shadows": 0, "vibrance": 0 } }`.
  Valid `scale_mode`: `"fill" | "fit" | "crop" | "tile" | "stretch"`.
- **Rasterize before pixel/roto operations:**
  ```json
  { "cmd": "pixel.rasterize", "params": { "id": "<image_node_id>" } }
  ```
  Wait one step / verify with `node.get` if the browser host queues async `__bd_rasterize` for image fills. If you need `pixel.flip` or `pixel.rotate90`, run it **immediately after `pixel.rasterize` and before attaching a mask** (flipping after masking can leave the mask unflipped). Also set `node.set_alt_text` (`{ "id": "...", "alt_text": "..." }`) on meaningful images.

---

## 3. Pick Real, Distinctive Fonts (Not Blind `Inter`)

Do **not** default to `Inter` for posters, sports graphics, editorial covers, or expressive branding. Match the reference's voice using Bleed's font curation RPCs:

| RPC | Exact Params | When to use |
|---|---|---|
| `fonts.like_paid` | `{ "name": "Helvetica" }` | Matching Helvetica, Akzidenz-Grotesk, Futura, Druk, Editorial New, Bodoni, Söhne, Neue Montreal, etc. |
| `fonts.vibe` | `{ "query": "swiss grotesk tight", "role": "display", "exclude_overused": true, "limit": 8 }` | Semantic search (`min_tier`, `category`, `subclass`, `variable_only`, `anchor`, `nudges`). Returns `{ vibe_loaded, count, fonts: [{ name, ... }] }` — **the family key is `name`!** |
| `fonts.pair` | `{ "display": "...", "genre": "editorial", "vibe": "...", "limit": 5 }` | Scored display + body + mono pairings with clash diagnostics. |
| `fonts.similar` | `{ "family": "...", "nudges": {}, "limit": 6 }` | Shift a candidate slightly sharper, warmer, wider, or more condensed. |
| `fonts.inspect` | `{ "family": "..." }` | Check exact available `weights`, italic support, axes, and tier (avoids `font-faux-style`). |
| `fonts.load` | `{ "family": "...", "weights": [400, 700], "italic": false }` | Queue the font in the browser host before rendering. |
| `fonts.specimen` | `{ "families": ["A", "B", "C"], "text": "European Hillclimb", "size": 64, "bg": "#f4f1ea" }` | Render a real specimen strip. Returns `in_catalog`, `loaded`, and `warnings` per family — **always check them and never trust an unloaded fallback!** Call `fonts.load` first and actually look at the rendered strip. |
| `fonts.missing` | `{}` | Verify zero missing fonts before finishing. |

### Micro-typography discipline (`text.style`)

Range edits preserve existing fields on overlapping spans. Check `result.warnings` for unknown families or unavailable static weights; the requested style is still saved.

`text.style` accepts: `id`, optional `start`/`end` (character range), `font_family`, `font_weight` (100–1000), `italic`, `font_size`, `line_height` (number or `"auto"`), `line_height_pct` (bool), `letter_spacing` (number), `letter_spacing_pct` (bool), `para_spacing`, `para_indent`, `align_h` (`"left"|"center"|"right"|"justify"`), `align_v` (`"top"|"middle"|"bottom"`), `auto_resize` (`"width_and_height"|"height"|"fixed"|"truncate"`), `decor` (`"none"|"underline"|"strikethrough"|"both"`), `text_case` (`"original"|"upper"|"lower"|"title"|"small-caps"`), `open_type` (e.g. `"tnum"` or `"liga,tnum"`), `var_axes` (e.g. `"wght=600"`), `trim_cap` (bool), `max_lines`, `color`.

- **Display tracking (≥ 48 px):** tight! Set `letter_spacing: -3` to `-5` with `letter_spacing_pct: true` (`-0.03em` to `-0.05em`). Avoid `< -6%` unless intentionally colliding.
- **Small uppercase labels (< 24 px):** open! Set `text_case: "upper"`, `letter_spacing: 6` to `12`, `letter_spacing_pct: true` (`+0.06em` to `+0.12em`).
- **Leading:** tight on giant display (`line_height: 85`–`105`, `line_height_pct: true`), comfortable on body (`135`–`155%`).
- **Numbers:** set `open_type: "tnum"` on KPIs, stats bars, tables, dates, timestamps, and aligned numerals.
- **No horizontal glyph scale:** `.Text` nodes do not squash/stretch width — match condensed or extended numerals/headlines by switching to a real condensed/extended family (e.g. `Roboto Condensed`, `Barlow Condensed`, `Big Shoulders Display`, `Syne`, `Archivo`).
- **Mixed styling inside one line:** use `text.set_spans` (`{ "id", "text"?, "spans": [{ "start", "end", "font", "weight", "italic", "size", "line_height", "color", "decor" }] }`).
- **Check exact weights:** only request weights reported by `fonts.inspect` so you don't trigger `font-faux-style`.

### Text gradient fills & solid strokes (live on `.Text` nodes!)

`.Text` nodes directly render **linear/radial gradient fills** and **inside/center/outside solid strokes** — ideal for outlined, hollow, metallic/chrome, and split-tone sports-graphic headlines (no need to outline to paths first):

```json
{ "cmd": "style.set_fill", "params": { "id": "<text_id>", "fill": { "kind": "linear", "p0": [0.5, 0], "p1": [0.5, 1], "stops": [{ "pos": 0, "color": "#FFFFFF" }, { "pos": 0.52, "color": "#D4D8DF" }, { "pos": 1, "color": "#6B7280" }] } } }
```
For **hollow outlined display text**, clear the fill (`fill: null`) and attach a solid stroke:
```json
{ "cmd": "style.set_fill", "params": { "id": "<text_id>", "fill": null } }
{ "cmd": "style.set_stroke", "params": { "id": "<text_id>", "color": "#F5F2EB", "weight": 3, "align": "outside" } }
```
Valid `align`: `"inside" | "center" | "outside"`. Use `style.add_fill` to stack a gradient sheen or texture over a solid text fill with its own `blend` mode.

---

## 4. Build Fast via Code

1. **Optionally open a turn** (groups edits into one undo step; also defers `Strict`-mode gating until `agent.turn_end`):
   ```json
   { "cmd": "agent.turn_begin", "params": { "label": "Build poster layout and typography" } }
   ```
2. **Create whole hierarchies atomically with `node.create_tree`:**
   Pass `parent` (optional, defaults to active page) and `tree` (or top-level node fields) with nested `children` and `"as"` aliases. Supported shorthand keys: `kind`, `name`, `as`, `x`, `y`, `w`, `h`, `fill`, `stroke`, `radius`, `smoothing`, `opacity`, `layout`, `gap`, `pad`, `align_main`, `align_cross`, `sizing_w`, `sizing_h`, `clip`, `text`, `font`, `size`, `weight`, `color`, `align`, `shader`, `shader_params`, `path`, `effects`, `children`. Returns `id`, `root_id`, `created_count`, `refs`, `ids`, and `lint` (a non-blocking lint preview in `Warn` mode; omitted inside an atomic `batch.run`, where lint runs once at the end of the batch).
3. **Chain dependent edits in one atomic `batch.run`:**
   Use `"as"` and `"$ref"` / `"$ref.id"` bindings:
   ```json
   {
     "cmd": "batch.run",
     "params": {
       "label": "Create poster root and title",
       "atomic": true,
       "commands": [
         { "cmd": "node.create", "as": "root", "params": { "kind": "frame", "name": "Poster — Main", "x": 0, "y": 0, "w": 1000, "h": 1400, "fill": "#f2efe6", "clip": true } },
         { "cmd": "node.create", "as": "title", "params": { "kind": "text", "parent": "$root.id", "name": "Display Title", "x": 64, "y": 80, "text": "KINETIC", "font_family": "Archivo", "font_size": 180, "font_weight": 800, "fill": "#111111" } },
         { "cmd": "text.style", "params": { "id": "$title.id", "letter_spacing": -4, "letter_spacing_pct": true, "line_height": 90, "line_height_pct": true } }
       ]
     }
   }
   ```
   Use `node.find` (alias of `tree.find`) to look up IDs by name, kind, text, or fill.
4. **Stacked fills with per-fill GPU blend modes & effects:**
   - **Per-fill blend modes** on stacked fills now composite on GPU! Append paints with `style.add_fill` `{ "id", "fill": { "kind": "solid"|"linear"|"radial"|"angular"|"diamond"|"image"|"noise"|"shader", ... }, "opacity": 0.35, "blend": "overlay" }` (great for layering subtle sheen gradients, radial light pools, or shaders onto one shape without bloating the layer tree).
   - Effects: `style.add_effect` `{ "id", "kind": "drop-shadow"|"inner-shadow"|"layer-blur"|"background-blur"|"noise", "x", "y", "radius", "spread", "color", "blend", "density" }`.
5. **Crisp custom vector marks, wordmarks, grids & badges:**
   - Use `import.svg` (`{ "svg": "<svg ...>...</svg>", "parent": "<id>", "x": 0, "y": 0 }`), `vector.set_path` (`{ "id", "d", "fill_rule": "nonzero"|"evenodd", "normalize": true, "shift_origin": true }`), `vector.offset` (`delta`), and `node.set_shape` (`arc_start`, `arc_sweep`, `arc_inner`, `point_count`, `ratio`). For rings, `node.create` and `node.set_shape` accept `inner_radius_px` measured against the smaller ellipse radius.
   - **Custom polygons without SVG `d`:** pass `points: [[x, y], ...]` (`>= 2` pairs, optional `closed: true` default for `>= 3` pts) to `node.create` with `kind: "vector"` or `kind: "polygon"` for trapezoids, chevrons, triangles, and custom hexagons.
   - **Curve-preserving, non-destructive `vector.boolean`:** `{ "ids": [base, ...], "op": "union"|"subtract"|"intersect"|"exclude", "non_destructive"?: true, "keep_originals"?: false }`. `ids[0]` is the base shape (for `subtract`, `ids[0]` minus `ids[1..]`), curves stay exact cubic Beziers (no polygonization), and the result is inserted at `ids[0]`'s sibling index. With `non_destructive: true` (default when `keep_originals` is not `true`), operands are nested as editable children of the returned `boolean` node (not drawn on top); updating/scaling/deleting a child or changing `bool_op` via `node.update` recomputes the cached path live. Returns `{ id, op, x, y, w, h, contours, anchors, curves, non_destructive, children }`.
   - **Parametric CSG builder `vector.construct`:** `{ "parent"?, "name"?, "x"?, "y"?, "fills"?, "strokes"?, "steps": [...] }` builds one clean normalized vector node from ordered steps (each with `op`, optional `as`/`id` and `intent`; `agent.schema` with `{"command":"vector.construct"}` lists the exact keys). Primitives: `rect`, `circle`, `ellipse`, `ring` (`cx,cy,r_outer,r_inner`), `arc_sector` (`cx,cy,r_outer,r_inner,start_deg,end_deg`), `capsule` (`x1,y1,x2,y2,r` or `x,y,w,h`), `squircle` (`n?: 4`), `polygon` (`cx,cy,r,sides` or `points`), `star` (`cx,cy,r_outer,r_inner,points`), `trapezoid` (`x,y,w_top,w_bottom,h`), `path`. Ops: `union`, `subtract`, `intersect`, `exclude` (via `inputs`, `target`, or inline `shape`/`with`), `round_corners`, `offset`, `mirror`, `radial_repeat`, `simplify`, `transform`.
   - **Clean-logo vector helpers:**
     - `vector.round_corners`: `{ "id", "radius", "radii"?, "indices"? }` fillets sharp line-line corners with circular-arc cubic Beziers (proportionally clamped on shared edges; curved corners untouched). It normalizes the new path, updates enclosing groups, and returns the new `x`, `y`, `w`, `h`.
     - `vector.simplify`: `{ "id", "tolerance"?: 0.25, "corner_angle_deg"?: 22, "fit_curves"?: true }` drops duplicate/collinear anchors and refits dense smooth line runs (`>= 6` segments) into compact cubic Beziers.
     - `vector.mirror`: `{ "id", "axis"?: "x"|"y"|"angle", "cx"?, "cy"?, "angle_deg"?: 0, "keep_original"?, "merge"?: false, "name"? }` reflects across `x = cx` (left/right), `y = cy` (top/bottom), or an angled line (defaults to node center); `merge: true` unions original + reflection with curves preserved.
     - `vector.radial_repeat`: `{ "id", "count": 2..64, "cx", "cy", "start_deg"?: 0, "sweep_deg"?: 360, "rotate_items"?: true, "merge"?: false, "keep_original"?, "name"? }` creates exact N-fold rotated copies or one merged curve-preserving `boolean` union.
   - `vector.outline_stroke` (`{ "id", "weight"?, "replace"?: true }`) respects `inside` / `center` / `outside` stroke alignment.
   - `Vector` and `Boolean` nodes support `corner_radius` (`node.set_radii` `{ "id", "radius": 12 }` or `radius` in `node.create_tree`), and resizing `w`/`h` (via `node.update` or parent `Scale`/stretch constraints) scales their vector path points (and nested boolean operands) proportionally.
   - **Path-origin semantics:** `vector.set_path` defaults to `space: "local", normalize: true, shift_origin: true`. It **adds** the path bounds origin to the node’s existing `x`/`y`. For a path in parent or frame coordinates, pass **`space: "parent"`** to replace `x`/`y` with the bounds origin (an existing x of 186 stays 186 for `M186 …`). In local space `shift_origin: false` retains the node origin. `normalize: false` keeps raw coordinates in either space. Gradients follow the new box by default; `preserve_gradients: true` keeps linear and radial fills and strokes fixed in parent pixels for unrotated, unflipped nodes with positive dimensions. `node.create` with `kind: "vector"` and `d` (or `points`) also normalizes and sets `x`/`y`/`w`/`h` from path bounds when `x` and `y` are omitted.
6. **UI & landing-page layouts:**
   Use `layout.set` (`mode`: `"free"|"vertical"|"horizontal"|"wrap"|"grid"`, `gap`, `cross_gap`, `pad`, `align_main`, `align_cross`, `sizing_w`, `sizing_h`, `grid_cols`, `grid_rows`, `clip`), `layout.set_sizing` (`w`/`h`: `"fixed"|"hug"|"fill"`, `abs_in_flow`), `node.set_radii` (`radius` or `tl/tr/br/bl`, `smoothing`), `grid.add`, and `node.round_to_pixels`. Horizontal and vertical stacks accept negative `gap` down to −4096 for overlaps. Pass `abs_in_flow: true` with `x` and `y` to place a child outside the flow.
7. **Procedural shaders (`shader.list`, `shader.set`, `shader.set_param`, `shader.set_code`):**
  - **Exact custom WGSL signature (WebGPU):** `fn shade(uv: vec2f, t: f32, res: vec2f) -> vec4f { return vec4f(uv.x, uv.y, 0.2, 1.0); }` (arg order is `uv`, `t: f32`, `res: vec2f` — NOT `(uv, size, time)`; or omit `fn shade` and pass only the body returning `vec4f`; `@param` slots are `u_params[0].x`, etc.). On WebGL2 fallback, use GLSL `vec4 shade(vec2 uv, float t, vec2 res)`. Do NOT add ugly dark scrims or break intentional artistic contrast solely to silence a `Warn`-mode linter finding on a poster — keep the artwork faithful and justify `Justifiable` rules honestly.

   - Built-in presets (call `shader.list` for exact parameter specs): `mesh_gradient`, `aurora`, `liquid_metal`, `grain_gradient`, `halftone`, `dot_matrix`, `voronoi`, `ripple`, `noise_field`, `god_rays`, `chromatic_glass`, `warp_stripes`, `neuro_noise`, `paper_texture`.
   - Apply: `{ "cmd": "shader.set", "params": { "id": "<node_id>", "shader": "paper_texture", "params": { "roughness": 0.4, "contrast": 0.3 }, "append": false } }`. (For smooth organic mottling with `noise_field`, set `contours: 0, speed: 0` — the default draws topographic contour lines.)
   - Custom WGSL: `{ "cmd": "shader.set_code", "params": { "id": "<node_id>", "code": "<wgsl>", "params": {} } }`.

---

## 5. Masking, Rotoing & Compositing Playbook

First check `agent.commands` with `{ "namespace": "mask" }` if unsure which helpers a build exposes (`mask.stats`, `mask.refine_edge`, `mask.from_path`, `mask.from_luminance`, `mask.levels`, `mask.gradient`, `mask.modify`, `mask.from_alpha`, `mask.put_gray_base64`, `mask.get_gray_base64`).

### A. AI Neural Cutout (BiRefNet-lite & U2-Netp, local WebGPU — USE `model: "ultra"` FOR HEROES!)
Bleed ships built-in, local-first, zero-npm WebGPU neural segmentation with full-resolution guided-filter edge refinement (`refine: true` by default). Check availability with `ml.status` `{}` (and optional `ml.preload` `{ "model": "ultra" }`). Models:
- `"ultra"` — **BiRefNet-lite `1024×1024`** (~110 ms, **best quality**: razor-sharp hair, fingers, crowded-stadium athletes, overlapping F1 cars/wings, dark silhouettes, shoes, products!). **Use `"ultra"` for every hero cutout!**
- `"hd"` — **BiRefNet-lite `512×512`** (~46 ms, great for secondary/background subjects).
- `"fast"` — **U2-Netp `320×320`** (~22 ms, 1.3 MB instant download).
- `"auto"` — uses `hd` when BiRefNet-lite is cached, else `fast`.
- `"classic"` — pure-Blood deterministic GrabCut/SLIC fallback (used automatically when WebGPU is unavailable).

1. Ensure the image is a pixel layer: `pixel.rasterize` `{ "id": "<img_id>" }` (supports `ids: [a, b, ...]`). Call `select.subject` / `select.object` / `pixel.remove_bg` as **standalone RPC calls** (not inside `batch.run`) so the async WebGPU neural runner executes cleanly!
2. Segment:
   - **One-shot hero cutout (recommended for single-subject photos!):** `pixel.remove_bg` `{ "id": "<pix_id>", "model": "ultra", "refine": true, "as_mask": true }` (strictly non-destructive: `decontaminate` defaults to `false` when `as_mask: true`; add `"decontaminate": 0.6` or run `pixel.decontaminate` once after finalizing the mask if a `3×` zoom shows a colored/bright background fringe).
   - **Whole salient subject (as selection):** `select.subject` `{ "id": "<pix_id>", "model": "ultra", "refine": true, "op": "replace" }`
   - **Isolate ONE person/car/object in a crowd or multi-subject photo (HUGE!):** pass a **tight bounding box** (+ optional `fg`/`bg` points to pick 1 of 2 overlapping subjects!) — Bleed crops with 15% context pad and runs BiRefNet-lite at full `1024×1024` right on that subject:
     `select.object` `{ "id": "<pix_id>", "model": "ultra", "x": 0.22, "y": 0.15, "w": 0.30, "h": 0.72, "fg": [[0.36, 0.45]], "bg": [[0.49, 0.45]], "normalized": true, "refine": true, "op": "replace" }`
     *(Always pass `normalized: true` for `0..1`, `node_space: true` for `0..node.w × 0..node.h`, or `surface_space: true` for native pixel-surface coords; check the returned `model_used`, `coord_space`, and any `warning`!)*
   - **Sky & focus-area selections:** `select.sky` `{ "id": "<pix_id>", "op": "replace" }` (for sky replacements!) and `select.focus_area` `{ "id": "<pix_id>", "threshold": 0.35, "op": "replace" }`.
   - **Flat white/black/solid-color unmixing (logos, ink, smoke, decals):** `pixel.color_to_alpha` `{ "id": "<pix_id>", "color": "#FFFFFF", "threshold": 0.0, "softness": 1.0 }`.
   - Point prompts (classic/refinement): `select.object_points` `{ "id": "<pix_id>", "fg": [[x,y],...], "bg": [[x,y],...] }`
3. Check `mask.stats` `{ "node_id": "<pix_id>" }` — verify `coverage_pct`, **`island_count`**, and **`largest_component_pct`** (if `island_count > 1` or `largest_component_pct < 90` on a single subject, inspect for stray players/blobs or a clipped limb!). Note `pixel.remove_bg` and `select.*` with `model: "ultra"` are already sharp — only use gentle `mask.refine_edge` (`radius: 1..2, shift_edge: -2..-4, contrast: 10..15`) if you see a fringe at 3× zoom, so you don't over-erode fine fingers/hair/spokes!
4. Optional edge-halo cleanup (when converting from selection):
   ```json
   { "cmd": "select.refine_edge", "params": { "id": "<pix_id>", "radius": 2, "smart_radius": true, "smooth": 1, "feather": 0.5, "contrast": 10, "shift_edge": -5, "decontaminate": 0.6 } }
   ```
   Or refine directly on an existing layer mask with `mask.refine_edge` `{ "node_id": "<pix_id>", "radius": 2, "smart_radius": true, "smooth": 1, "feather": 0.5, "contrast": 15, "shift_edge": -5, "decontaminate": 0.6 }`, inspect **alpha-weighted `coverage_pct`** (and `soft_edge_px`) with `mask.stats` `{ "node_id": "<pix_id>" }`, and remove leftover edge halos with `pixel.decontaminate` `{ "node_id": "<pix_id>", "amount": 0.7 }`.
5. Convert to a non-destructive layer mask: `mask.from_selection` `{ "id": "<pix_id>", "invert": false }`, then clear the selection with `select.modify` `{ "op": "clear" }`.
6. Tune mask softness/density: `mask.set` `{ "id": "<pix_id>", "enabled": true, "inverted": false, "density": 1.0, "feather": 0.5, "linked": true }`.

### B. Hard/busy background or crisp geometric object (car, shoe, product, architecture, sculpture)
- **Bézier pen-path roto (razor-sharp, editable):**
  1. Create a `vector` node with smooth cubic `C` SVG `d` tracing the silhouette (`node.create` `{ "kind": "vector", "d": "M ... C ... Z", "fill": "#ffffff" }`, or `vector.set_path`).
  2. Group it with the photo (`node.group`), put the **vector mask at the bottom** of the group (index `0`, `node.reorder` `{ "id": "<vec_id>", "direction": "back" }`), and call:
     ```json
     { "cmd": "node.set_mask", "params": { "id": "<vec_id>", "mask": "vector" } }
     ```
  - **Direct raster Bézier roto (preferred on pixel layers):** `mask.from_path` `{ "node_id": "<pix_id>", "d": "M ... C ... Z", "op": "replace"|"add"|"subtract"|"intersect", "even_odd": false, "feather": 0.8, "invert": false, "node_space": true }` (default `node_space: true` uses `0..node.w × 0..node.h`; pass `"surface_space": true` for raw pixel-surface coords, or `"normalized": true` for `0..1` coords; returns `mask_w`, `mask_h`, `coord_space`; `select.bezier` does the same on the active selection). Combine with `mask.modify` `{ "node_id", "op": "feather"|"expand"|"contract"|"smooth"|"border"|"invert"|"fill"|"clear", "radius": 1.5 }` and `mask.from_alpha` `{ "node_id", "invert": false }` (for PNGs with existing transparency). For custom/external 8-bit mattes, use `mask.put_gray_base64` `{ "node_id", "w", "h", "gray_b64" }` and `mask.get_gray_base64` `{ node_id, w?, h?, format?: "gray"|"png" }`. The default returns raw `gray_b64`; PNG returns `png_b64`.
- **Edge-snapping & touch-ups on a pixel layer:**
  - `select.magnetic` `{ "id", "anchors": [[x,y],...], "width": 16, "contrast": 0.1, "freq": 20, "aa": true }`
  - `select.quick` `{ "id", "strokes": [{ "x": 120, "y": 200, "radius": 24, "subtract": false }] }`
  - `select.polygon` `{ "id", "points": [[x,y],...], "aa": true, "even_odd": false }`
  - `select.wand` `{ "id", "x", "y", "tolerance": 20, "contiguous": true, "aa": true }` — `tolerance` accepts a `0..1` fraction (scaled `× 255`, e.g. `0.08`) **or** `1..255` raw Oklab (e.g. `20`).
  - `select.modify` `{ "op": "feather"|"expand"|"contract"|"smooth"|"border"|"invert"|"all"|"clear", "radius": 1 }`
  - Touch up the resulting mask directly with `mask.paint`:
    ```json
    { "cmd": "mask.paint", "params": { "id": "<pix_id>", "points": [[x0,y0],[x1,y1]], "value": 0, "size": 14, "hardness": 0.3, "opacity": 1.0, "flow": 0.8 } }
    ```
    (`value`: `255` / `"white"` reveals, `0` / `"black"` hides.)

### C. Hair, smoke, fire, clouds, glass, ink, botanicals & white/black-studio photos
- **Black-background smoke/fire/glow/flowers:** set `node.set_blend` `{ "id", "blend": "screen" }` (or `"lighten"` / `"linear-dodge"`) and crush the dark background to pure black with `adjust.add` `{ "id", "kind": "levels", "params": { "in_black": 0.12, "gamma": 1.0, "in_white": 0.92 } }`.
- **White-background ink/etching/halftone/studio object:** set `node.set_blend` `{ "id", "blend": "multiply" }` and push paper to pure white with `levels` (`in_white: 0.85..0.92`).
- **True luminance mask (works over any color):** duplicate the photo, place the copy at the **bottom** of a group, desaturate/choke it with `adjust.add` (`black-white` + `levels` tightening `in_black`/`in_white`), and call `node.set_mask` `{ "id": "<luma_id>", "mask": "luminance" }`. Even faster on a pixel layer: call `mask.from_luminance` `{ "node_id": "<pix_id>", "source_node_id": "<opt>", "channel": "luma"|"r"|"g"|"b"|"max"|"min", "invert": false, "in_black": 0.1, "gamma": 1.0, "in_white": 0.85 }`, then tighten the edge with `mask.levels` `{ "node_id": "<pix_id>", "in_black": 0.15, "gamma": 0.9, "in_white": 0.8, "out_black": 0, "out_white": 1 }`.
- **Color-keyed isolation:** `select.color_range` `{ "id", "color": "#000000", "fuzziness": 0.18 }` → `select.modify` `{ "op": "invert" }` → `mask.from_selection`. `fuzziness` accepts a `0..1` fraction (`× 200`, e.g. `0.18`) **or** `1..100` percent (`× 2`, e.g. `18`), scaled to engine `0..200`. Also accepts `preset`: `"highlights"|"midtones"|"shadows"|"reds"|"yellows"|"greens"|"cyans"|"blues"|"magentas"|"skin-tones"`.

### D. Seamless poster fade-outs
Place a `rect` filled with a linear/radial gradient (opaque white → transparent, or white → black) at the **bottom** of a group containing the subject/photo, and call `node.set_mask` `{ "id": "<grad_id>", "mask": "alpha" }` (or `"luminance"`). Or paint directly onto a layer mask (preserving an existing roto cutout via `op: "multiply"`): `mask.gradient` `{ "node_id": "<pix_id>", "x0": 0.5, "y0": 0.65, "x1": 0.5, "y1": 1.0, "from": 255, "to": 0, "shape": "linear"|"radial"|"reflected", "op": "multiply", "normalized": true }`. To merge/bake masked pixel layers, use `pixel.composite_into` `{ "src_id", "dst_id", "blend": "normal", "opacity": 1, "dx": 0, "dy": 0 }` or `pixel.stamp_visible` `{ "ids": [...], "name": "Stamped" }`.

### E. Photo or texture inside giant display text or a shape (bottom-up mask rule!)
- **Group mask:** put the mask layer (text, vector, or shape) at the **bottom** of the group (index `0`), put all clipped content **above** it, and call `node.set_mask` `{ "id": "<mask_id>", "mask": "vector" }` (or `"alpha"` / `"luminance"`).
- **Single-layer clipping mask:** put the texture/photo directly above the target node and call `node.set_mask` `{ "id": "<texture_id>", "clipped_to_below": true }`.

### F. Unified poster grading, 3D LUTs & blend modes
Use **exact kebab-case** `kind` tags with `adjust.add` (`{ "id", "kind", "opacity": 1.0, "blend": "normal", "params": { ... } }`):

| `kind` | Key `params` (or `p0..p11`) |
|---|---|
| `levels` | `in_black` (0..1), `gamma` (0.1..9.99, def 1), `in_white` (0..1), `out_black` (0..1), `out_white` (0..1), `channel` (0=RGB,1=R,2=G,3=B) |
| `curves` | Attach, then call `adjust.set_curves` `{ "id", "channel": "rgb"\|"r"\|"g"\|"b", "points": [[0,0],[0.25,0.2],[0.75,0.82],[1,1]] }` |
| `gradient-map` | Call `adjust.set_gradient_map` `{ "id", "stops": [...], "reverse": false, "opacity": 1, "blend": "normal" }` (duotones & global tint!) |
| `hue-sat` | `hue` (-180..180), `saturation` (-1..1), `lightness` (-1..1), `colorize` (bool) |
| `vibrance` | `vibrance` (-1..1), `saturation` (-1..1) |
| `temp-tint` | `temp` (-1..1), `tint` (-1..1) |
| `tone` | `highlights`, `shadows`, `whites`, `blacks`, `clarity`, `dehaze` (-1..1) |
| `black-white` | `reds`, `yellows`, `greens`, `cyans`, `blues`, `magentas` (or `p0..p5`) |
| `exposure` | `exposure` (-5..5 EV), `offset` (-0.5..0.5), `gamma` |
| `brightness-contrast` | `brightness` (-1..1), `contrast` (-1..1) |
| `posterize` / `threshold` | `levels` (2..64) / `level` (0..1) |
| `dither` | `levels` (e.g. `2`..`8`), `mode` (numeric dither mode) |
| `halftone` | `dot_px` (6), `angle` (45), `color` (bool or 0/1) |
| `film-grain` | `amount` (0.15), `size` (1.0), `seed` (1) |
| `add-noise` | `amount` (0..1), `mono` (bool — `false` for chromatic ink/sensor grain!), `gaussian` (bool), `seed` (int) |
| `chromatic-aberration` | `amount` (px, e.g. 1..4), `angle` (deg) |
| `vignette` | `amount` (-1..1; **positive `+0.25..+0.45` darkens corners**, negative lightens corners!), `midpoint` (0.5), `feather` (0.5) |
| `bloom` | `threshold` (0.75), `intensity` (0.5), `radius` (12) |
| `unsharp-mask` | `amount` (0..5), `radius` (1.5), `threshold` (0..1) |
| `gaussian-blur` / `motion-blur` | `radius` (px) / `distance` (px), `angle` (deg) |
| `selective-color` | `range` (`0..8`: R/Y/G/C/B/M/W/N/K), `cyan`, `magenta`, `yellow`, `black` (-1..1), `relative` (0/1, def 1) |
| `channel-mixer` | `rr,rg,rb, gr,gg,gb, br,bg,bb` (-2..2), `mono` (0/1), `constant` (-1..1) |
| `photo-filter` | `preset` (`1..9` or name: Warming 85/81, Cooling 80/82, Sepia, Deep Red/Blue, Emerald, Amber) or `color` hex, `density` (0..1), `preserve_luma` (0/1) |
| `split-tone` | 3-way grading: `shadow_hue` (0..360), `shadow_sat` (0..1), `mid_hue`, `mid_sat`, `highlight_hue`, `highlight_sat`, `balance` (-1..1) |
| `shadows-highlights` | `shadows` (0..1), `highlights` (0..1), `midtone_contrast` (-1..1), `radius` (2..64, def 16) |
| `replace-color` | `target_hue` (0..360), `fuzziness` (5..180), `hue_shift` (-180..180), `sat_shift` (-1..1), `light_shift` (-1..1), `min_sat` (0..1) — great for recoloring jerseys/cars! |
| `dehaze` | `amount` (-1..1; `+` cuts haze, `-` adds dreamy atmospheric haze!), `radius` (2..24) |
| `lens-blur` | Bokeh blur: `radius` (0..32), `boost` (0..2), `threshold` (0.3..1), `blades` (0=circle, 5..8=polygon) |
| `median` | Dust & scratches: `radius` (1..4), `threshold` (0..1) *(use `denoise` for noise reduction)* |
| `oil-paint` | Painterly Kuwahara: `radius` (1..6), `sharpness` (0..1) — great for sports illustrations! |
| `solarize` | `threshold` (0..1), `amount` (0..1) |
| `polar-coords` | `mode` (0=rect→polar, 1=polar→rect), `amount` (0..1) |
| `wave` | `amp_x`, `amp_y` (0..60), `freq_x`, `freq_y` (0.5..20), `phase` (0..360), `wave_type` (0=sine, 1=tri, 2=sq) |
| `lens-flare` | `x`, `y` (0..1), `brightness` (0..2), `hue_shift` (-180..180), `style` (0=Warm 50mm, 1=35mm Prime, 2=Anamorphic) |
| `glow-edges` | `width` (0.5..4), `brightness` (0.2..4), `invert` (0=neon, 1=ink sketch on white), `mono` (0/1) |

- **12 Built-in Cinematic 3D LUTs & 10 Duotones (zero setup!):** Call `adjust.list_luts` `{}`, then apply directly:
  - `adjust.apply_lut` `{ "id": "<node_or_root_id>", "preset": "warm_print", "strength": 0.65 }` — presets: `warm_print`, `soft_portrait`, `cinema_slate`, `tungsten_night`, `classic_mono`, `street_mono`, `teal_orange`, `bleach_bypass`, `neo_noir`, `golden_hour`, `faded_matte`, `cross_process` (embedded in `.bleed` automatically!).
  - `adjust.apply_duotone` `{ "id": "<node_id>", "preset": "crimson_ink", "opacity": 0.25, "blend": "soft-light" }` — presets: `noir`, `crimson_ink`, `cyanotype`, `sepia`, `cobalt_bone`, `acid_lime`, `sunset_gold`, `forest_cream`, `infrared`, `thermal`.
- **One-step Photo Color Matching & Pro Raster Ops:**
  - `pixel.match_color` `{ "id": "<fg_pix>", "source_id": "<bg_pix>", "luminance": 0.6, "color": 0.7, "fade": 0.25 }` (Reinhard Oklab transfer — instantly matches a cutout's lighting & color cast to the background!).
  - `pixel.auto_wb` `{ "id" }`, `pixel.equalize` `{ "id" }`, `pixel.desaturate` `{ "id" }`, `pixel.frequency_separation` `{ "id", "radius": 6 }`, `pixel.warp` `{ "id", "preset": "arc|arch|bulge|shell-lower|shell-upper|flag|wave|fish|rise|squeeze|twist", "bend": 0.3 }`, `pixel.trim` `{ "id" }`, `pixel.canvas_size`, `pixel.layer_via_copy` / `pixel.layer_via_cut`, `pixel.merge_down` / `pixel.merge_visible` (`stamp: true`) / `pixel.flatten`, `select.fill` / `select.stroke`, `pixel.extract_palette` `{ "id", "count": 6 }`, `pixel.red_eye`, `pixel.patch_heal`, `export.psd_base64`.
- **9 Layer Styles (`style.add_effect`):** `drop-shadow`, `inner-shadow`, `layer-blur`, `background-blur`, `noise`, **`outer-glow`** (`radius, spread, color, blend` def `screen`), **`inner-glow`**, **`bevel-emboss`** (`x, y` light dir, `radius` size, `spread`/`depth` `0..100` def `75`, `color`), **`color-overlay`** (`color, blend`). Setting `fill_opacity: 0` on an unstroked leaf keeps its layer styles visible!
- **`Blend If` (on `node.set_blend` / `node.update` / `node.create`):** `{ "id", "blend_if": { "channel": "gray"|"r"|"g"|"b", "this": [lo_a, lo_b, hi_a, hi_b], "under": [lo_a, lo_b, hi_a, hi_b] } }` (`0..255`, `null` resets) — smoothly knock out dark smoke backgrounds, bright paper whites, or let underlying texture highlights bleed straight through ink/type without a mask!

- **Live non-destructive 3D LUT (`.cube`):** Bleed renders `.cube` 3D LUTs live and non-destructively! You can even synthesize a compact `LUT_3D_SIZE 8` or `17` cinema-grade `.cube` (teal-orange, warm-print warm highlights / cyan shadows, bleach bypass) in code and attach it with:
  ```json
  { "cmd": "adjust.import_lut", "params": { "id": "<node_or_root_id>", "cube": "LUT_3D_SIZE 8\n...", "name": "cinema-grade.cube", "strength": 0.75, "bake": false } }
  ```
- **Exact `blend` tags** (`node.set_blend` `{ "id", "blend", "opacity", "fill_opacity" }`): `pass-through`, `normal`, `darken`, `multiply`, `color-burn`, `linear-burn`, `lighten`, `screen`, `color-dodge`, `linear-dodge`, `overlay`, `soft-light`, `hard-light`, `vivid-light`, `linear-light`, `pin-light`, `hard-mix`, `difference`, `exclusion`, `subtract`, `divide`, `hue`, `saturation`, `color`, `luminosity`.
- **Inspect mask edges at 3–4× zoom!**
  ```json
  { "cmd": "render.rect", "params": { "x": 280, "y": 420, "w": 220, "h": 220, "scale": 3 } }
  ```
  Look for white/dark fringes, chopped hair/petals, jagged polygons, or mismatched lighting. Fix them before moving on.

### G. Multi-Image Compositing (2–4 real photos that look like ONE photograph!)

A "pasted-on sticker" composite fails for three reasons: messy edges, mismatched black points/color temperature, and zero contact shadow or light wrap. Fix all three on every composite:

1. **Cutout on busy backgrounds (crowds, stadiums, trees):**
   - Start with **native WebGPU `BiRefNet-lite` (`model: "ultra"`)** — it handles busy crowds, stadiums, hair, fingers, and overlapping cars in ~110 ms! Call `pixel.remove_bg` `{"id", "model": "ultra", "refine": true, "as_mask": true}` for single-subject photos, or `select.object` with `model: "ultra"` + a tight `normalized: true` bounding box (+ 1–3 `fg`/`bg` points when 2 subjects touch) to isolate one athlete/car from a crowd (always standalone, not inside `batch.run`). Only fall back to manual touch-ups if `3×` zoom shows a leftover edge:
     - Run `select.object` with a tight bounding box plus **5–10 `fg` and `bg` points** (place `bg` points right inside tricky gaps like underarms, between legs, and beside jerseys), **OR**
     - Use **precision `mask.from_path`**: inspect a zoomed render (or temporary coordinate grid) of the photo, trace smooth cubic Bézier `C` contours (never a jagged 12-point polygon!) with `feather: 0.8..1.2`, and **subtract enclosed holes** (between arms/legs/jersey/spokes/handles) using `op: "subtract"`:
       ```json
       { "cmd": "mask.from_path", "params": { "node_id": "<pix_id>", "d": "M ... C ... Z", "op": "replace", "feather": 1.0, "node_space": true } }
       { "cmd": "mask.from_path", "params": { "node_id": "<pix_id>", "d": "M ... C ... Z", "op": "subtract", "feather": 0.8, "node_space": true } }
       ```
   - Only if a `3×` zoom shows a visible halo or colored background spill, gently refine the mask (and run `pixel.decontaminate` **at most once**, after any `mask.from_path` touch-ups — skip on clean `ultra` edges, B&W, or dark-on-dark hair):
     ```json
     { "cmd": "mask.refine_edge", "params": { "node_id": "<pix_id>", "radius": 1.5, "smart_radius": true, "smooth": 0.5, "feather": 0.4, "shift_edge": -3, "contrast": 12, "decontaminate": 0 } }
     { "cmd": "pixel.decontaminate", "params": { "node_id": "<pix_id>", "amount": 0.6 } }
     ```
     (Tune `radius: 2..3`, `shift_edge: -4..-8`, `contrast: 15..25`.) Check `mask.stats` (`coverage_pct` should match the real subject silhouette), **compare the full cutout silhouette side-by-side against the source photo** (confirm zero missing torso, arms, legs, jersey, chin/beard, or punched-out eyes — never use `mask.from_luminance` on solid shadowed subjects; reserve it for smoke/fire/glass/double exposures or dark hair on flat white studio backdrops), and **always inspect `render.rect` at `scale: 3`** on the hardest boundary (shoulders, hair, hands, and bright/dark edges)! Note `pixel.decontaminate` preserves `mask == 0` RGB so later `mask.from_path` `op: "add"` restores cleanly.
2. **Match lighting, black point & color temperature across every photo:**
   - Sample or visually compare the darkest shadow and brightest highlight of the background vs. foreground (`pixel.sample`). A foreground with crushed `#050505` blacks over a hazy `#1E2430` background immediately looks fake.
   - Attach per-subject matching adjustments to the foreground cutout:
     - `levels`: lift `out_black` (e.g. `0.04..0.12`) or crush `in_black` to match the background's exact shadow floor; tame `out_white` if the scene is moody/nighttime.
     - `curves` + `adjust.set_curves`: gentle RGB S-curve to match contrast, plus `r` and `b` channel shifts so shadows absorb the background's ambient hue (e.g. cool blue shadows, warm amber highlights).
     - `temp-tint`: align warm/cool key light and green/magenta cast.
     - `hue-sat`: pull back clashing saturation (`saturation: -0.08..-0.22`) — slightly desaturated subjects blend far better than neon-clashing stock photos.
   - Add a **shared global grading stack** on the root frame (or top grading group) so every photo lives in the same atmosphere: subtle `adjust.set_gradient_map` at `opacity: 0.15..0.30` with `blend: "soft-light"` or `"color"` (or a live `adjust.import_lut` `.cube` at `strength: 0.4..0.7`), `vignette` (`amount: 0.25..0.45` — **positive darkens corners**, negative lightens!), and unified `film-grain` (so foreground and background share identical grain size!).
3. **Ground the subject (contact shadow + ambient glow + rim light):**
   - **Contact shadow (tight + dark):** place a small dark ellipse/vector directly under feet, tires, or product base (tinted to the scene's shadow color, not sterile pure black), blur with `style.add_effect` `layer-blur` (or `adjust.add` `gaussian-blur`, `radius: 6..18`), `node.set_blend` `multiply`, `opacity: 0.55..0.80`.
   - **Cast/ambient shadow (wide + soft):** add a second larger, offset, softer blurred ellipse/vector (`radius: 28..60`, `multiply`, `opacity: 0.25..0.45`) pointing *away* from the key light.
   - **Rim light / backlight spill:** place a soft radial gradient (or blurred, tinted duplicate of the cutout) right behind the shoulders/head in the accent or stadium-light color on `screen` or `color-dodge` (`opacity: 0.25..0.55`), **plus** a thin `inner-shadow` on the cutout's lit edge:
     ```json
     { "cmd": "style.add_effect", "params": { "id": "<pix_id>", "kind": "inner-shadow", "x": -4, "y": 2, "radius": 8, "spread": 0, "color": "#FF9E44B0", "blend": "screen" } }
     ```
     (Flip `x`/`y` signs to match where the key light hits — and add a second subtle cool `inner-shadow` on the opposite side for dramatic split-lighting! Keep `x`/`y` subtle, `2..5 px`, and **skip** `screen` rim-light `inner-shadow` on flat print/editorial posters, overcast daylight sky composites, or unlit cropped edges where a glowing outline reads fake.)
4. **Seamless blends & Double Exposure:**
   - **Bottom/edge fade:** preserve an existing cutout mask while fading the torso/horizon cleanly with `mask.gradient` (`op: "multiply"`, `normalized: true`, `x0: 0.5, y0: 0.62, x1: 0.5, y1: 0.98, from: 255, to: 0`).
   - **Double exposure:**
     1. Place a high-contrast B&W portrait silhouette (roto'd or choked with `black-white` + `levels`) at the **bottom** of a group as an `alpha` or `luminance` mask (`node.set_mask`), **or** apply `mask.from_luminance` + `mask.levels` directly.
     2. Put the secondary world photo (mountain, pine forest, city skyline, smoke, stadium, waves, flowers) inside the group above it on `screen` / `lighten` (for bright/ivory paper double exposures) or `multiply` / `overlay` (for rich dark/inked double exposures), positioned so its silhouette echoes the crown/jaw/shoulders (e.g. trees/peaks emerging from the top of the head, softly unmasked upward!).
     3. Layer a **second soft-masked copy of the portrait's eyes/face** on top at `opacity: 0.40..0.60` (radial `mask.gradient` or soft `mask.paint`) so emotional likeness stays razor-clear.
5. **Atmospheric FX layers (real 3D depth):**
   - Take real smoke, fire, sparks, embers, lightning, dust, rain, or water-splash photos shot on black → attach `levels` (`in_black: 0.12..0.22`, `in_white: 0.90..0.96` to crush the background to pure `#000000` so zero rectangular edge shows!) + `node.set_blend` `"screen"` (or `mask.from_luminance` for colored backgrounds), and feather outer edges with `mask.gradient` (`shape: "radial"`, `op: "multiply"`).
   - Place FX **both behind** the subject (larger, softer, slightly blurred) **and slightly in front** of the subject's lower edge/shoulders (smaller, crisper, lower opacity `0.35..0.65`) to lock the cutout inside the space!

### H. Sports Graphics & Game-Day / Athlete Poster Playbook (ESPN / Nike / NBA / F1 / UFC grade!)

Build around the classic **5-plane depth stack** (bottom → top):

1. **Plane 1 — Graded Backdrop:** dark/moody stadium, arena, court, track, or textured concrete/paper/shader (`gaussian-blur` `radius: 4..10` + `black-white` or team-color `adjust.set_gradient_map` + `vignette` `amount: 0.45` — positive darkens!). Keep mid-frame contrast calm enough that the athlete and headline pop immediately.
2. **Plane 2 — Secondary Giant Ghosted Photo:** a close-up intense portrait or second action pose (keep **one consistent athlete/subject identity** and harmonize jersey colors with the poster palette!) scaled huge (1.3–2× normal), `opacity: 0.25..0.55`, treated with `black-white` + `halftone` (`dot_px: 4..7, angle: 45`) or team-color `gradient-map`, and faded seamlessly on 2–3 sides with `mask.gradient` (`op: "multiply"`) so no hard photo rectangle ever shows.
3. **Plane 3 — Massive Display Typography (behind the hero!):**
   - Athlete surname, giant jersey number (`23`, `07`, `99`), or event call (`MATCHDAY`, `RACE WEEK`, `FIGHT NIGHT`, `FINALS`).
   - Tight tracking (`letter_spacing: -3` to `-5`, `letter_spacing_pct: true`), tight leading (`82..94%`), edge-to-edge scale.
   - Mix **filled / gradient-filled `.Text`** with **stacked hollow stroked outline `.Text`** (`style.set_fill` `fill: null` + `style.set_stroke` `weight: 2..4, align: "outside"`), or repeat the word 3× vertically (solid center, outlined echo above/below at 35–60% opacity).
   - Find authentic faces via `fonts.vibe` `{ "query": "bold condensed sports poster", "role": "display" }` or `fonts.like_paid` `{ "name": "Druk" }` — strong picks to verify with `fonts.inspect` / `fonts.specimen`: `Anton`, `Bebas Neue`, `Oswald`, `Big Shoulders Display`, `Barlow Condensed`, `Teko`, `Archivo Black`, `Syne`, `Clash Display`, `Tanker`.
4. **Plane 4 — Hero Full-Body Action Cutout (overlapping IN FRONT of the giant headline!):**
   - Roto'd cleanly per §5G (no crowd halos, holes between arms/legs subtracted, `pixel.decontaminate` `0.75`).
   - Punchy sports-editorial crispness: `tone` (`clarity: 0.4`, subtle `highlights`/`shadows` shaping) + `unsharp-mask` (`amount: 0.8..1.4, radius: 1.2, threshold: 0.02`).
   - **Speed trail (optional for action/motorsport):** place a duplicate of the cutout slightly behind and offset along the motion vector with `motion-blur` (`distance: 18..40, angle: ...`) at `opacity: 0.25..0.45` (tinted with team color or `screen`).
   - **Team-color rim light:** soft radial backlight behind shoulders + crisp `inner-shadow` (`screen`) along the lit edge, plus grounded contact shadow if feet/tires are visible (or `mask.gradient` bottom fade into the stats bar/smoke).
5. **Plane 5 — Foreground Graphics & Finish:**
   - Sharp diagonal speed bars/ribbons, torn-paper or halftone accent strip, crisp geometric jersey-number/crest badge, and a disciplined **matchup / stats / date / venue micro-grid** separated by `1px` hairlines with `open_type: "tnum"` (e.g. `31.4 PPG  |  8.2 REB  |  6.9 AST`, `SUN 19:30 EST · ARENA`).
   - Subtle foreground smoke/sparks/chalk/water-spray on `screen`, unified `halftone` / `paper_texture` / `film-grain` (`0.08..0.14`), and optional subtle `chromatic-aberration` (`amount: 1..2`) on an accent/FX layer or outer edge.
   - **Discipline:** authentic sports-card / Nike / broadcast-editorial polish — **NO generic SaaS rounded pills, NO glowing glassmorphism cards, NO "Elevate Your Game" fluff, NO bloated widget clutter!**

### I. Authentic Print, Lithograph & Vintage Finish

The single fastest giveaway of a flat digital recreation is **huge mathematically flat solid fills overlaid with only uniform, monochrome high-frequency noise** and razor-sharp vector seams. Always stack four layers of organic realism on print, poster, and vintage work:

1. **Asymmetric low-frequency tonal variation (paper sheen & ink mottling):**
   - Layer 2–3 huge, very soft, **off-center** radial/linear gradients (or a `mesh_gradient` / `noise_field` shader with `contours: 0, speed: 0`) at `opacity: 0.04..0.10` using `multiply`, `soft-light`, or `overlay` (or stacked directly via `style.add_fill` with per-fill `blend`). This creates real roller variation, subtle paper wave, and lighting falloff across large ink blocks.
2. **Real paper/concrete texture photo:**
   - Source a real paper, cardstock, newsprint, or concrete texture photo and place it full-bleed on top with `multiply` (for light/warm paper) or `soft-light` / `overlay` (for dark posters) at `opacity: 0.10..0.25`. This adds genuine organic fibers, subtle creases, edge wear, and dust flecks that procedural noise alone cannot fake.
3. **Ink softness, lifted blacks & physical overprint:**
   - Avoid sterile pure `#000000` and `#FFFFFF` on vintage/printed work — use `#141316` (or `#1A1817`) for deep ink and `#F3EFE6` (or `#EFEAE0`) for paper stock.
   - **Overprint black ink:** when dark text or keylines cross multiple colored ink fields, use one lifted warm charcoal (e.g. `#383630`–`#42403A`) with `node.set_blend` `"multiply"` (instead of an opaque `normal` dark fill) so the underlying cyan/orange/magenta physically tints the ink!
   - **Optical print softness & misregistration:** apply a subtle `0.3–0.6 px` `gaussian-blur` (inspect a seam at `3×` zoom — if the GPU backend visually keeps a 1 px razor step at `0.5 px`, raise `radius` to `1.0–1.5 px` until you see a gentle 2–3 px lithographic transition!), or duplicate a color/type plate offset by `0.5–1.5 px` on `multiply` for authentic risograph/litho misregistration. Keep tiny printer imprints/colophons slightly muted so they don't look freshly laser-set.
4. **Fine grain (and subtle chromatic variation):**
   - Finish with `film-grain` (`amount: 0.06..0.14, size: 1.0..1.4`) — and for scanned archival color prints, pair a whisper of chromatic `add-noise` (`amount: 0.02..0.05, mono: false, gaussian: true, seed: 7`) so R/G/B channels aren't 100% identically correlated.

### J. Fast, Clean Workflow Notes

- **Never place a photo blind:** visually inspect every candidate photo (check framing, pose, lighting direction, resolution, and zero watermarks) before uploading and masking.
- **Use distinct photos on composites:** on composite and sports pieces, integrate **`>= 2` distinct real photos** (e.g. hero action + ghosted portrait + stadium/texture, not 2 copies of the same file).
- **Mandatory 3× edge crop:** alongside `render.png`, always render and visually inspect a `3×` `render.rect` crop of your **hardest mask edge** (hair, shoulder against bright type, fingers, petals, wheel spokes — or tightest ink seam/micro-type on pure-vector work).
- **Keep `.bleed` exports lean & safe:**
  - Flip/rotate pixel layers *before* creating a `MaskSurface`.
  - When duplicating a masked pixel node via `node.duplicate`, avoid editing the duplicate's mask in place if it shares `mask_id` with the original — create a fresh node from the already-uploaded `asset_hash` (`style.set_image_fill` + `pixel.rasterize`) only when you need a *different* mask.
  - Don't create 15–20+ redundant full-resolution rasterized copies (each adds megabytes of tiles); reuse vector/image fills for unmasked backdrops and keep `output.bleed` comfortably under ~25 MiB (below the ~27 MiB raw ceiling) when using MCP or HTTP so base64-encoded `export.bleed_base64` / `import.bleed_base64` stays under the 36 MiB MCP/HTTP message cap (the agent WebSocket frame limit is 64 MiB, or ~45 MB raw; pass `include_history: false` when calling `export.bleed_base64` directly on heavy multi-photo docs).

---

## 6. Critique, Lint & Iterate (2–3 Visual Rounds)

1. **Render full frame:**
   `render.png` `{ "id": "<root_frame_id>", "scale": 1, "som": false }` (use `som: true` only when locating node IDs; always run a clean `som: false` render before `agent.turn_end`).
2. **Compare side-by-side against the reference** (and inspect your `3×` edge crop) and list the top 5 gaps:
   - Proportions, margins, and negative space (use `inspect.bounds` and `inspect.measure` `{ "a", "b" }`)
   - Font choice, `in_catalog`/`loaded` status, weight, optical scale, tracking, and line breaks
   - Color temperature, black-point match, contrast, shadow depth, and saturation (use `inspect.contrast`)
   - Cutout/mask edge halos, enclosed holes, contact shadows, rim light, and subject-to-background integration
   - Small authentic details (credits, hairlines, badges, dates, catalog numbers, low-frequency mottling + paper texture + grain)
3. **Run the 157-rule 3-tier linter:**
   ```json
   { "cmd": "rules.check", "params": { "frame_id": "<root_frame_id>", "max_items": 25 } }
   ```
   - Inspect `passed`, `blocked`, `genres[].genre`, `scores`, `slop_risk`, `hard_count` / `justifiable_count` / `advisory_count`, `truncated`, and `findings` (each entry carries its severity in `findings[].tier`: `"hard"`, `"justifiable"`, or `"advisory"`). In `Warn` mode (default), a check can return `passed: false` with `blocked: false`, so inspect `passed` and `findings[].tier` rather than only `blocked` to avoid missing hard failures. Call `rules.explain` `{ "rule": "R035" }` if a rule is unclear.
   - **Fix real issues first** (contrast, clipping, missing fonts, faux styles, spacing, `tnum`, missing alt text).
   - **Never try to override `Hard` rules** — `rules.override` refuses them (`hard_rule_forbidden`).
   - **Justified overrides (`Justifiable` rules only):** when breaking a rule is genuinely required for artistic or reference fidelity (e.g. a full-bleed crimson Swiss poster hitting `accent-chroma-budget`, or an edge-bleeding photo hitting `overflow`), call `rules.override`:
     ```json
     {
       "cmd": "rules.override",
       "params": {
         "overrides": [
           {
             "rule": "accent-chroma-budget",
             "node_id": "<node_id>",
             "category": "artistic-intent",
             "reason": "Full-bleed #e11d48 magenta field and #f25c3b circles recreate the 1966 Swiss exhibition poster palette."
           }
         ]
       }
     }
     ```
     Valid `category` tags: `user-requested`, `brand-match`, `domain-convention`, `optical-adjustment`, `artistic-intent`, `data-viz`, `content-sample`. In `Warn` mode (default), any non-empty short reason is accepted with no override budget (and `R153`/`R154` do not block). In `Strict` mode, reasons must be concrete and non-boilerplate (15–280 chars, 4+ distinct words, non-duplicate, with evidence/anchor for `user-requested`/`brand-match`/`optical-adjustment`/`data-viz`) and per-turn, per-frame (default 3/frame for UI, 6/frame for `editorial`/`photo`/`landing`/`social-og`), and per-session budgets are enforced. Findings emitted as `tier: "justifiable"` (including `R003`/`R049` on expressive genres unless clearly unreadable) can be overridden; `tier: "hard"` cannot.
4. **Re-render after every fix round**, then do 2–3 focused visual polish rounds (do not stop at the first rough draft).
5. **Close the turn (if you opened one):**
   ```json
   { "cmd": "agent.turn_end", "params": { "max_items": 20 } }
   ```
   In `Strict` mode, if `agent.turn_end` refuses with blocking findings, your turn stays **open** and your edits are preserved — fix (or honestly justify), call `render.png`, and retry `agent.turn_end` (up to 3 repair rounds).
6. **Export `.bleed`:**
   Call `export.bleed_base64` `{ "include_history": false }` for heavy multi-photo composites (or `true` for light vector docs; self-contained `.bleed` with layers, tiles, masks, assets, rules, and thumbnail; inspect with `bleed.inspect` and round-trip with `import.bleed_base64`).

### Gradients, multi-fills, and single-side strokes
- `style.set_fill` accepts `fills: [...]` to replace the full paint stack in one call, and `fill: null` / `fill: []` / `fills: []` for a transparent frame or shape (also accepted on `node.create`).
- **Skew-free gradients on non-square nodes:** pass `units: "px"` (node-local) or `units: "parent_px"` (shared frame-space gradient across multiple shapes), `p0_px`/`p1_px` (aliases `start_px`/`end_px`), or CSS `angle_deg` (`0` = up, `90` = right, `180` = down). Stop positions accept `pos`, `offset`, `t`, or `position`. For radial circles on non-square nodes, pass `cx`, `cy`, `r_px` (or `rx`, `ry`, `rot_deg`).
- **Perceptual gradients (no muddy gray midpoints):** pass `color_space: "oklch"` (or `"oklab"`) and optional `hue_mode` (`shorter|longer|increasing|decreasing`); stops expand smoothly with gamut-mapped chroma and matching transparent-stop RGB.
- `style.set_stroke` accepts `sides` as `"top"|"right"|"bottom"|"left"|"x"|"y"|"all"|"none"`, `[t, r, b, l]`, or `{top, right, bottom, left}`.

### Extensible graphic-design styles (`design_style.*`)
Distinct from shared paint/text `style.*` resources. Bleed ships 26 calibrated graphic-design styles across four families (Classic & Print, Modern Digital & UI, Editorial & Expressive, Logo & Mark Craft), persisted per document in `.bleed` when applied or customized:
- Browse & inspect: `design_style.list`, `design_style.get` (includes matching fonts in the catalog).
- Apply & calibrate lint: `design_style.apply { id, frame_id?, seed_tokens?, palette_index?, seed_text_styles? }` (binds to a frame or document, optionally seeds tokens/text styles, and calibrates non-Hard lint rules; `id: null` clears).
- Create & remix: `design_style.create` (from scratch or fork `parent`), `design_style.update`, `design_style.delete`, `design_style.from_frame`, `design_style.from_images` (1–16 PNG/JPEG/RGBA references), `design_style.blend { a, b, weight_b }`.
- Check & share: `design_style.check { frame_id?, style_id?, top?, png_b64? }`, `design_style.import`, `design_style.export`.

### Font matching, specimens, and exact text fitting
- `fonts.match_image`: pass `path` (local CLI/stdio MCP) or `png_b64`/`image_b64` (or `rgba_b64`+`w`+`h`) with optional `crop: {x, y, w, h}` — no need to send huge raw RGBA strings. **Always pass `text`** (the exact visible string in the crop) plus optional `candidates` / `category` / `weight` / `italic` / `max_candidates` (default 64, up to 120) to run Stage 2 real-font render-and-compare, which returns `fitted_weight`, `fitted_italic`, `fitted_font_size`, `fitted_letter_spacing_px`, `fitted_x`, and `fitted_y` directly in image coordinates. Supply up to 120 family names. They take priority over the automatic quota; `candidates_only: true` with a nonempty list restricts both stages to those names. Check `skipped_candidates` for `{name, reason}` entries (`not_in_catalog` or `load_failed`).
- `fonts.specimen`: renders a real `1200×H` PNG specimen strip via the browser renderer in both CLI `exec` and MCP, with verified post-load `loaded` and `fallback_possible` flags.
- `text.fit_box`: `{ id, x, y, w, h, space?: "parent"|"frame"|"world", fit_tracking?: true, min_tracking_em?, max_tracking_em?, apply?: true, mode?: "ink"|"box" }` — solves `font_size`, `letter_spacing`, and `(x, y)` in one call so a live editable text node matches a target ink bounding box in parent (default), nearest enclosing frame/component, or page coordinates. Group bounds refit after sibling targets are anchored. Use parent space across rotated or flipped axes. In a batch, place fits after text edits; the browser measures the final nodes in one session. Inspect each step’s `result`: `measured: "browser"` includes `err_px`, while `estimated: true` has `err_px: null`. Moves, renames and paint-only changes preserve measured text metrics. A line with no character gaps or a range with its own tracking keeps its spacing; check `warnings` and `err_px.dw`.
- `style.fit_gradient` (read-only): use `fonts.match_image` image and crop inputs. In source pixels, restrict samples with `mask_polygon: [[x,y],…]` (3–256 points) and skip up to 64 `exclude_rects: [{x,y,w,h},…]`. Choose `kind: "linear"` (default), `"radial"` or `"auto"`, `stops: 2..8` (default 2) or `"auto"` (2–5, adaptive positions), and `min_alpha` (default 200). Radials fit `cx,cy,rx,ry,rot_deg`; `elliptical: false` or nearly circular fits use `r_px`. Pass `fill` to `style.set_fill` in a parent sharing the image origin. With `layers: 2..4` (default 1), pass `fills` for the full stack, including translucent overlays that improve the fit. `rmse` and `max_err` score the stack in 0–255 sRGB units.
- `render.rect`: rounds `x` and `y` to the nearest output pixel at the effective scale, and rounds the output width and height up to whole pixels.
