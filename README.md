# GLB Inspector

A small pipeline for testing whether [Tripo](https://tripo3d.ai)'s text-to-3D
generation respects explicit dimensions in a prompt (e.g. "50mm x 30mm x
20mm"). It generates GLB models from dimensioned prompts, measures their
actual bounding-box proportions with `trimesh`, and compares the two in a
browser-based viewer.

**Finding so far:** absolute scale is always off (models come out normalized
to a unit bounding box), but that's expected and fixable with a constant. The
real question is *aspect ratio* — whether the ratio between width/height/depth
matches what was requested — since that error can't be fixed by scaling.

## Quick start

```bash
npm install
npm run dev        # or double-click start.command on macOS
```

Then open the printed `localhost` URL to view the models and their measured
metrics side by side.

## Regenerating results

```bash
pip install trimesh numpy matplotlib requests
python analyze.py         # measures public/models/*.glb -> public/results.json + chart.png
python fetch_tripo.py      # generates any missing "tripo" test cases (needs TRIPO_API_KEY, see .env.example)
```

## Project structure

```
public/
  models/          # .glb files (analyzed and viewable)
  results.json     # analyze.py output, consumed by the web viewer
src/
  main.js          # three.js viewer: load GLB, auto-fit camera, show metrics table
analyze.py          # measures bounding-box aspect error for each model
fetch_tripo.py       # submits prompts to the Tripo API and downloads the resulting GLBs
test_cases.json      # prompt + requested dimensions for each test case
chart.png            # aspect-error bar chart, grouped by test category
```

See [glb-inspector-spec.md](glb-inspector-spec.md) for the full design notes
(test methodology, Three.js setup details, debugging checklist).
