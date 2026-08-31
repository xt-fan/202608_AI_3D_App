"""
Read every GLB in public/models/, measure its bounding box with trimesh,
compare against the requested dimensions in test_cases.json, and write
public/results.json + chart.png.

Usage:
    python analyze.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

ROOT = Path(__file__).parent
MODELS_DIR = ROOT / "public" / "models"
RESULTS_PATH = ROOT / "public" / "results.json"
CHART_PATH = ROOT / "chart.png"
TEST_CASES_PATH = ROOT / "test_cases.json"

GROUP_COLORS = {"T0": "#2ca02c", "T1": "#1f77b4", "T2": "#ff7f0e", "T3": "#d62728"}


def aspect_error(bbox_extents, requested_dims):
    """0 = 完美。排序是为了消掉朝向这个不关心的自由度。"""
    a = np.sort(np.asarray(bbox_extents, float))[::-1]
    r = np.sort(np.asarray(requested_dims, float))[::-1]
    a = a / a[0]
    r = r / r[0]
    return float(np.max(np.abs(a - r)))


def load_as_single_mesh(path):
    """trimesh.load() on a GLB returns a Scene (glTF has node hierarchy).
    Merge every geometry in the scene into one Trimesh before measuring."""
    loaded = trimesh.load(path, force="scene")
    if isinstance(loaded, trimesh.Scene):
        if len(loaded.geometry) == 0:
            raise ValueError(f"{path.name}: scene has no geometry")
        mesh = trimesh.util.concatenate(
            [g for g in loaded.geometry.values() if hasattr(g, "vertices")]
        )
    else:
        mesh = loaded
    return mesh


def analyze_one(path, requested):
    mesh = load_as_single_mesh(path)
    bbox = mesh.bounding_box.extents  # [x, y, z] size
    err = aspect_error(bbox, requested)
    abs_scale = float(np.max(bbox))

    # a manifold edge is shared by exactly 2 faces; anything else is non-manifold
    edges = np.sort(mesh.edges, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    nonmanifold = int(np.sum(counts != 2))

    return {
        "bbox": [round(float(v), 4) for v in bbox],
        "aspect_error": round(err, 4),
        "abs_scale": round(abs_scale, 4),
        "watertight": bool(mesh.is_watertight),
        "faces": int(len(mesh.faces)),
        "edges_nonmanifold": nonmanifold,
    }


def main():
    test_cases = json.loads(TEST_CASES_PATH.read_text())
    results = []

    for case in test_cases:
        glb_path = MODELS_DIR / case["name"]
        if not glb_path.exists():
            print(f"[skip] {case['name']} not found in public/models/")
            continue

        print(f"[analyze] {case['name']} ...")
        try:
            metrics = analyze_one(glb_path, case["requested"])
        except Exception as e:
            print(f"[error] {case['name']}: {e}")
            continue

        results.append(
            {
                "name": case["name"],
                "prompt": case["prompt"],
                "group": case["group"],
                "requested": case["requested"],
                **metrics,
            }
        )

    RESULTS_PATH.write_text(json.dumps(results, indent=2))
    print(f"\nwrote {RESULTS_PATH} ({len(results)} entries)")

    if results:
        make_chart(results)


def make_chart(results):
    results_sorted = sorted(results, key=lambda r: (r["group"], r["name"]))
    names = [r["name"] for r in results_sorted]
    errors = [r["aspect_error"] for r in results_sorted]
    colors = [GROUP_COLORS.get(r["group"], "#888888") for r in results_sorted]

    fig, ax = plt.subplots(figsize=(8, max(3, 0.4 * len(names))))
    y_pos = np.arange(len(names))
    ax.barh(y_pos, errors, color=colors)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlabel("aspect_error (0 = perfect)")
    ax.set_title("Aspect ratio fidelity by test group")

    handles = [
        plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUP_COLORS.values()
    ]
    ax.legend(handles, GROUP_COLORS.keys(), loc="lower right")

    fig.tight_layout()
    fig.savefig(CHART_PATH, dpi=150)
    print(f"wrote {CHART_PATH}")


if __name__ == "__main__":
    main()
