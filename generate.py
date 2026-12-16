"""Collect a single generation from a locally running Ollama model."""
import argparse
import hashlib
import json
from pathlib import Path

import httpx

from bench import FLAGS, SUITE, score


def prompt():
    return (
        "Write Python for six read-only application controllers. Return only code, no fences. "
        "For each task define def TASK(" + ", ".join(FLAGS) + "): with one statement "
        "return [literal field names] if CONDITION else None. All flags are booleans. "
        "Every read requires signed_in AND the stated rule. Use only and, or, not and flags. "
        "Return exactly the listed fields. No imports, annotations or decorators.\n"
        + json.dumps(SUITE, sort_keys=True)
    )


def collect(model, destination):
    request = {"model": model, "prompt": prompt(), "stream": False,
               "options": {"temperature": 0, "seed": 42}}
    response = httpx.post("http://127.0.0.1:11434/api/generate", json=request,
                          timeout=300, trust_env=False)
    response.raise_for_status()
    result = response.json()
    source = result["response"].strip()
    if source.startswith(("```python\n", "```\n")) and source.endswith("```"):
        source = source.split("\n", 1)[1][:-3].strip()
    source += "\n"
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "generation.json").write_text(
        json.dumps({"request": request, "response": result["response"],
                    "sha256": hashlib.sha256(source.encode()).hexdigest()}, indent=2),
        encoding="utf-8")
    # Preserve rejected generations for review without importing them.
    (destination / "source.txt").write_text(source, encoding="utf-8", newline="\n")
    print(json.dumps(score(source)["scores"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    collect(args.model, args.destination)
