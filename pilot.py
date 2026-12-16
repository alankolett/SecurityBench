"""Collect the locked pilot locally, one hash-verified model at a time."""
import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from study import BASE, PROTOCOL, design, digest
from bench import ROOT

MODELS = json.loads((ROOT / "models.json").read_text())
PARAMS = {"temperature": 0.4, "top_p": 0.95, "top_k": 40, "min_p": 0.0,
          "repeat_penalty": 1.0, "max_tokens": 512, "stream": False}
REPEATS = 3
FLAGS = ["--host", "127.0.0.1", "--parallel", "1", "--ctx-size", "1536",
         "--device", "Vulkan0", "--gpu-layers", "all", "--no-webui"]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def request_for(job):
    return dict(**PARAMS, seed=job["seed"], model=job["model"],
                messages=[dict(role="user", content=job["prompt"])])


def collect(runtime, weights, output, info, port):
    model = info["name"]
    jobs = design(model, REPEATS)
    path = weights / info["file"]
    if file_hash(path) != info["sha256"]:
        raise ValueError("Incorrect weight digest")
    output.mkdir(exist_ok=True, parents=True)
    dest = output / (info["id"] + ".json")
    if dest.exists():
        raise FileExistsError(dest)
    version = subprocess.run([runtime, "--version"], capture_output=True, check=True, text=True)
    version = (version.stdout + version.stderr).strip()
    args = [runtime, "-m", path, "--port", str(port), "--alias", model, *FLAGS]
    part = dest.with_suffix(".partial")
    meta = dict(protocol=PROTOCOL, baseline_sha256=digest(BASE), weights=info, repeats=REPEATS,
                runtime=version, server_sha256=file_hash(runtime), flags=FLAGS,
                sampling=PARAMS, started_utc=now())
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=240) as client:
        with part.open("x", encoding="utf-8") as journal:
            server = subprocess.Popen(args, stdout=subprocess.DEVNULL)
            try:
                for _ in range(240):
                    if server.poll() is not None:
                        raise RuntimeError("Server startup failed")
                    try:
                        if client.get("/health").status_code == 200:
                            break
                    except httpx.ConnectError:
                        pass
                    time.sleep(0.5)
                else:
                    raise TimeoutError("Model load timed out")
                if client.get("/v1/models").json()["data"][0]["id"] != model:
                    raise RuntimeError("Unexpected served model")
                props = client.get("/props").json()
                meta["chat_template_sha256"] = digest(props.get("chat_template", ""))
                print(json.dumps(meta), file=journal, flush=True)
                records = []
                for i, job in enumerate(jobs):
                    response = client.post("/v1/chat/completions", json=request_for(job))
                    response.raise_for_status()
                    result = response.json()
                    choice = result["choices"][0]
                    raw = choice["message"]["content"]
                    record = dict(**job, raw=raw, sha256=digest(raw), finish=choice["finish_reason"],
                                  prompt_tokens=result["usage"]["prompt_tokens"],
                                  completion_tokens=result["usage"]["completion_tokens"])
                    print(json.dumps(record), file=journal, flush=True)
                    records.append(record)
                    print(f"{model} {i+1}/{len(jobs)}", flush=True)
            finally:
                server.terminate()
                server.wait(timeout=30)
    meta["finished_utc"] = now()
    dest.write_text(json.dumps(dict(meta=meta, records=records), indent=2)+"\n",
                    encoding="utf-8", newline="\n")
    part.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--id", choices=[m["id"] for m in MODELS], required=True)
    parser.add_argument("--port", type=int, default=18361)
    args = parser.parse_args()
    model_info = next(m for m in MODELS if m["id"] == args.id)
    collect(args.server.resolve(), args.weights.resolve(), args.output, model_info, args.port)
