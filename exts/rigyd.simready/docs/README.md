# Rigyd SimReady Importer

Convert any 3D model, text prompt, or image into a physics-enabled **SimReady USD**
asset with [Rigyd](https://rigyd.com) — without leaving Isaac Sim. The result is
referenced straight onto the active stage with mass, collision, and friction
already set, so it simulates as soon as you press **Play**.

## Setup

1. Get an API key from your Rigyd dashboard (`rgyd_live_…`).
2. Open **Window → Rigyd**, paste the key, and click **Save key**.
3. Click **Test connection** to confirm.

## Use

- Enter the **robotic task** above the generation controls (e.g. *"grasp and
  place the object"*).
- **Text → SimReady** — type an object description (e.g. *"a wooden dining chair"*)
  and click **Generate & load**.
- **Images → SimReady** — describe the object and select one image or four
  views ordered front, right, back, left, then click **Generate & load**.
- **3D file → SimReady** — browse to a `.glb/.gltf/.fbx/.obj/.stl/.ply/.usd*`
  file (optionally set a target triangle count) and click **Convert & load**
  (no robotic task needed).

Generation prices depend on the asset and method; check current Rigyd pricing.
The API selects the generation method automatically. SimReady conversion of a
generated prototype is free; direct 3D-file conversion is charged separately.

The panel shows live status/progress while the job runs on Rigyd, then downloads
the USD package and adds it under `/World`.

## How it works

Version **1.1.0** submits text/images to `/api/compositions/generate` with
automatic SimReady conversion enabled, polls the composition, and follows its
linked conversion job. Versions 1.0.x use a retired generation endpoint and
return HTTP 405; install this update and reload the extension.

The extension talks to the Rigyd public API (`api.rigyd.com`), polls to
completion, downloads the self-contained `format=usd` result ZIP (USD + payloads + textures
with correct relative paths), unzips it locally, and references the `.usd` onto
the stage.
