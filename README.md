# rigyd-isaac-sim

An **NVIDIA Isaac Sim / Omniverse Kit extension** that brings the
[Rigyd](https://rigyd.com) SimReady conversion pipeline into the simulator.
Convert any 3D model, text prompt, or image into a physics-enabled SimReady USD
asset and reference it straight onto your stage — no manual download/drag.

> Rigyd already emits **native SimReady USD** (Z-up, `metersPerUnit=1.0`, with
> mass / center-of-mass / inertia / friction / restitution), so this extension is
> a thin API client + stage loader, not a format converter.

## Install (local)

1. Clone this repo.
2. In Isaac Sim: **Window → Extensions → ☰ → Settings → + (Extension Search
   Paths)** and add the absolute path to this repo's `exts/` folder.
3. Find **rigyd.simready** in the extension list and enable it (toggle "Autoload"
   to keep it on).
4. Open **Window → Rigyd**, paste your `rgyd_live_…` API key, **Save key**, then
   **Test connection**.

## Use

| Flow | Input | Cost |
|------|-------|------|
| Text → SimReady | an object description + robotic task | Query API pricing |
| 3D file → SimReady | `.glb/.gltf/.fbx/.obj/.stl/.ply/.usd*` | Query API pricing |
| Image → SimReady | 1 or 4 images + object description + robotic task | Query API pricing |

For text and images, enter the robotic task above the generation controls
(e.g. "grasp and place the object"). For images, also describe the object and
provide one image or four views ordered front, right, back, left. The current
API plans a rigid or articulated asset and selects its generation method
automatically. Prototype generation is paid; its SimReady conversion is free.

The panel submits generation to `POST /api/compositions/generate` with
`auto_submit: true`, polls the composition, then tracks its linked conversion
job. 3D files continue to use `POST /api/conversions`. It downloads the
self-contained `format=usd` result ZIP, unzips it, and references the `.usd`
under `/World`. Press **Play** to simulate.

## Layout

```
exts/rigyd.simready/
  config/extension.toml        # metadata + Kit dependencies
  rigyd/simready/
    extension.py               # omni.ext.IExt — window + Window-menu toggle
    panel.py                   # omni.ui window; async submit/poll/load
    api_client.py              # stdlib urllib client for the Rigyd API
    loader.py                  # unzip result + reference USD onto the stage
    settings.py                # persisted API key (carb /persistent)
  docs/README.md, docs/CHANGELOG.md
```

## Status

**v1.2.0** — the "Target triangles" field is gone: the Rigyd API no longer
reduces meshes.

**v1.1.1** — repository link in the extension metadata points at the rigyd
org; same behaviour as v1.1.0.

**v1.1.0** — text and image generation migrated to the current Asset Composer
API. Versions 1.0.x call the retired `/api/conversions/generate` endpoint and
receive HTTP 405. Reload the extension after installing this update.

## Verification

Run `python3 -m unittest discover -s tests -v` for local HTTP workflow and USD
package regression tests (no Isaac Sim or API key required). Stage insertion is
stubbed in these tests; use Isaac Sim's Python for the actual stage check.

With `RIGYD_API_KEY` configured, exercise a real image generation:

```bash
python3 scripts/smoke_test.py --images /path/to/chair.png \
  --prompt "a wooden chair" --task "move the chair"
```

This starts a paid generation. To verify the resulting asset in Isaac Sim:

```bash
./python.sh /path/to/rigyd-isaac-sim/scripts/isaac_test.py --usd /path/to/chair.usd
```

## License

MIT — see [LICENSE](./LICENSE).
