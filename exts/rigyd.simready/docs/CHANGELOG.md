# Changelog

## [1.2.0] - 2026-12-22
- The "Target triangles" field is gone, because the Rigyd API no longer reduces
  meshes. A 3D file is converted with the triangles it has.
- Versions up to 1.1.1 keep working as long as that field is empty. With a
  number in it, the API answers with an error, before anything is charged.

## [1.1.1] - 2026-12-11
- Extension metadata: the repository link now points at
  github.com/rigyd/rigyd-isaac-sim. No behaviour change from 1.1.0.

## [1.1.0] - 2026-10-27
- Fix HTTP 405 for text/image generation by migrating from the retired
  `/conversions/generate` endpoint to `/compositions/generate`.
- Add required object-description and robotic-task inputs; enable automatic
  SimReady submission and follow the composition's linked conversion job.
- Preserve single-image and ordered four-view uploads and the existing
  3D-file conversion and USD package loading flow.
- Remove outdated fixed credit labels; report generation/conversion timeouts.
- Add local HTTP, workflow, and USD package regression tests and update smoke
  tests for the current API.

## [1.0.1] - 2026-06-08
- Re-release on a fresh tag to trigger the Community Registry crawler. Rolls up
  the post-1.0.0 polish: client usage-attribution headers and ASCII-only labels
  / status bar (the Kit font lacked the arrow/ellipsis glyphs).

## [1.0.0] - 2026-06-04
First public release.
- Three conversion flows — **Text**, **Images (1 or 4)**, and **3D file** →
  SimReady: submit, poll, download the `format=usd` result ZIP, and reference the
  physics-enabled USD onto the active stage.
- Persisted API key; account header with signed-in user + credit balance.
- Custom percentage progress bar (hidden when idle) and an inset status bar.
- Validated end-to-end on NVIDIA Isaac Sim (textures + SimReady physics intact).
