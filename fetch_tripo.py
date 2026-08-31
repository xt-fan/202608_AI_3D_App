"""
Drive the Tripo text-to-model API for every "tripo" entry in test_cases.json:
submit -> poll until success -> download the GLB into public/models/.

The API key lives only here (server/script side), read from the environment.
Never put it in src/main.js or any browser-facing code.

Usage:
    export $(grep -v '^#' .env | xargs)   # or use python-dotenv
    python fetch_tripo.py                 # runs every case whose GLB is missing
    python fetch_tripo.py t2_bracket_01   # run just one case by name (without .glb)
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).parent
MODELS_DIR = ROOT / "public" / "models"
TEST_CASES_PATH = ROOT / "test_cases.json"

API_BASE = "https://openapi.tripo3d.ai/v3"
MODEL_VERSION = "v3.1-20260211"
POLL_INTERVAL_S = 5
POLL_TIMEOUT_S = 600


def load_env_file():
    """Minimal .env loader so this works without python-dotenv installed."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def get_api_key():
    key = os.environ.get("TRIPO_API_KEY")
    if not key or key == "your-tripo-key-here":
        raise RuntimeError(
            "TRIPO_API_KEY not set. Put your real key in .env (see .env.example)."
        )
    return key


def submit_job(prompt, api_key):
    resp = requests.post(
        f"{API_BASE}/generation/text-to-model",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={"prompt": prompt, "model": MODEL_VERSION},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    task_id = data["data"]["task_id"]
    return task_id


def poll_job(task_id, api_key):
    headers = {"Authorization": f"Bearer {api_key}"}
    start = time.time()
    while time.time() - start < POLL_TIMEOUT_S:
        resp = requests.get(f"{API_BASE}/tasks/{task_id}", headers=headers, timeout=30)
        resp.raise_for_status()
        task = resp.json()["data"]
        status = task["status"]
        print(f"    status={status} progress={task.get('progress')}")

        if status == "success":
            return task
        if status in ("failed", "cancelled", "unknown"):
            raise RuntimeError(f"task {task_id} ended with status={status}")

        time.sleep(POLL_INTERVAL_S)

    raise TimeoutError(f"task {task_id} did not finish within {POLL_TIMEOUT_S}s")


def download_glb(task, dest_path):
    # model URLs expire ~5 min after success, so download right away
    glb_url = task["output"]["model_url"]
    resp = requests.get(glb_url, timeout=120)
    resp.raise_for_status()
    dest_path.write_bytes(resp.content)


def run_case(case, api_key):
    dest_path = MODELS_DIR / case["name"]
    print(f"[{case['name']}] prompt={case['prompt']!r}")

    task_id = submit_job(case["prompt"], api_key)
    print(f"  submitted task_id={task_id}")

    task = poll_job(task_id, api_key)
    download_glb(task, dest_path)
    print(f"  saved -> {dest_path}")


def main():
    load_env_file()
    api_key = get_api_key()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    test_cases = json.loads(TEST_CASES_PATH.read_text())
    tripo_cases = [c for c in test_cases if c["source"] == "tripo"]

    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only:
        tripo_cases = [c for c in tripo_cases if c["name"] == f"{only}.glb"]
        if not tripo_cases:
            print(f"no test case named {only}")
            return

    for case in tripo_cases:
        dest_path = MODELS_DIR / case["name"]
        if dest_path.exists() and not only:
            print(f"[skip] {case['name']} already exists")
            continue
        try:
            run_case(case, api_key)
        except Exception as e:
            print(f"[error] {case['name']}: {e}")


if __name__ == "__main__":
    main()
