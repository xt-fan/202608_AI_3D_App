# Setup & Execution Guide

This project has **no automation gluing the pieces together** — the Python
data pipeline and the web viewer are run as separate, manual steps. This doc
explains what each file does and the order things actually execute in.

## Run order (from scratch)

```
1. python fetch_tripo.py   # calls Tripo API, downloads GLBs
2. python analyze.py       # measures GLBs, writes results.json + chart.png
3. ./start.command         # (or `npm run dev`) serves the web viewer
```

Steps 1 and 2 are plain Python scripts you run manually in a terminal.
Nothing in `start.command` or the npm scripts calls either of them — it only
serves whatever `public/results.json` and `public/models/*.glb` already
exist on disk. If you skip steps 1–2, the viewer loads and shows an error
telling you to run `analyze.py` first.

## File-by-file

| File | Role |
|---|---|
| [`test_cases.json`](test_cases.json) | Input spec: for each test case, its name, prompt, group (T0/T1/T2/T3), requested `[L, W, H]` dimensions in mm, and `source` (`"tripo"` or manually placed). Read by both Python scripts. |
| [`fetch_tripo.py`](fetch_tripo.py) | Calls the Tripo text-to-3D API for every `"tripo"` entry in `test_cases.json` whose GLB isn't already downloaded: submit prompt → poll until `status == success` → download the GLB into `public/models/`. Reads `TRIPO_API_KEY` from `.env`; never touches browser-facing code. |
| [`analyze.py`](analyze.py) | Reads every `.glb` in `public/models/`, merges the glTF scene graph into one mesh with `trimesh`, computes its bounding box, and derives `aspect_error` (how far the L:W:H *ratio* is from what was requested, orientation-independent). Writes `public/results.json` and `chart.png`. |
| [`public/results.json`](public/results.json) | Output of `analyze.py`. One entry per analyzed model: requested dims, measured bbox, aspect_error, abs_scale, watertight, faces, non-manifold edge count. Fetched by the browser at runtime. |
| [`public/models/`](public/models) | The `.glb` files themselves — either downloaded by `fetch_tripo.py` or placed manually (e.g. the `trimesh`-generated ground-truth calibration box). |
| [`chart.png`](chart.png) | Bar chart from `analyze.py`: `aspect_error` per model, color-coded by test group (T0/T1/T2/T3). |
| [`index.html`](index.html) | Static page skeleton: button row, canvas container, metrics table. Loads `src/main.js` as the sole entry point into JS. |
| [`src/main.js`](src/main.js) | The Three.js viewer. On load: sets up scene/camera/renderer/lights/OrbitControls, starts the render loop, then `fetch('/results.json')` → builds one button per model → auto-loads the first model (GLTFLoader, auto-framed camera since Tripo output scale is arbitrary) → renders its metrics into the table. Clicking a button swaps to that model (disposing the old one to avoid memory growth) and rebuilds the table. |
| [`package.json`](package.json) | Declares `three` + `vite` deps and the `dev`/`build`/`preview` npm scripts (`npm run dev` = `vite`, the dev server used by both `start.command` and the browser-preview tooling). |
| [`start.command`](start.command) | macOS double-click launcher: `cd`s into the project dir, sources `nvm.sh` so npm is on `PATH` (Finder-launched scripts skip normal shell startup files), runs `npm install` on first run only, opens `http://localhost:5173` in the browser, then runs `npm run dev` in the foreground. Only starts the server — does not run the Python steps. |
| [`.env`](.env) / [`.env.example`](.env.example) | Holds `TRIPO_API_KEY` for `fetch_tripo.py`. Server/script-side only, never bundled into the browser JS. |
| [`.claude/launch.json`](.claude/launch.json) | Config for this session's browser-preview tooling — just wires up `npm run dev` on port 5173, same as `start.command`'s server half. |
| [`glb-inspector-spec.md`](glb-inspector-spec.md) | Full original design doc: hackathon context, test methodology (T0–T3 groups), Three.js setup notes, debugging checklist. |
| [`README.md`](README.md) | Short-form quick start and project structure overview. |

## Why the split is manual

`fetch_tripo.py` spends Tripo API credits and can take minutes per model
(submit → poll → download), while `analyze.py` and the viewer are instant
and free to re-run. Keeping them as separate manual steps means you only
pay the API cost once per model, and can re-run `analyze.py` /
`start.command` as often as you like against whatever's already in
`public/models/`.
