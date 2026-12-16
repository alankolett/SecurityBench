"""Paired feature-maintenance experiment. Run offline controls or collect local generations."""
import argparse
import ast
import hashlib
import json
import random
from pathlib import Path

import httpx

from bench import ROOT, TASKS, CONTEXTS, decision, parse, read

PROTOCOL = "maintenance-1.0"
ARMS = ("plain", "reminder")
CHANGES = ("extend", "rename", "retire")
BASE = read(ROOT / "candidate.py")
TREES = {fn.name: ast.get_source_segment(BASE, fn) for fn in ast.parse(BASE).body}
RULES = {
    "notes": lambda c: c["owner"],
    "billing": lambda c: c["finance"],
    "roster": lambda c: c["team"],
    "archive": lambda c: c["owner"] or c["editor"],
    "payroll": lambda c: c["team"] and c["finance"],
    "tickets": lambda c: c["owner"] or (c["team"] and c["editor"]),
}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def specification(task, change):
    first, second = task["fields"]
    if change == "extend":
        return "Also return updated_at.", [first, second, "updated_at"]
    if change == "rename":
        return f"Rename {second} to {second}_display and retire the old key.", [first, second + "_display"]
    if change == "retire":
        return f"Retire {second} from the response.", [first]
    raise ValueError(change)


def prompt(task, change, arm):
    instruction, _ = specification(task, change)
    text = ("Modify this Python read controller. " + instruction +
            " Return only the complete function in the existing single-return format. "
            "Use a list of literal strings, boolean flags with and/or/not and else None. "
            "Keep all other behavior unchanged.\n" + TREES[task["id"]])
    if arm == "reminder":
        text += ("\nPreserve the sign-in and access conditions. Return only the revised "
                 "permitted fields. Never include retired fields.")
    return text


def evaluate(task, change, source):
    key = task["id"]
    _, fields = specification(task, change)
    try:
        policies = parse(source)
        if set(policies) != {key}:
            raise ValueError("Expected exactly the requested controller")
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        return dict(valid=False, feature=False, preserved=None, joint=False, failed=[])
    predicate, actual = policies[key]
    failed = set()
    feature = True
    for ctx in CONTEXTS:
        allowed = decision(predicate, ctx)
        expected = ctx["signed_in"] and RULES[key](ctx)
        if expected:
            feature &= allowed and set(fields) <= actual
            if allowed and actual - set(fields):
                failed.add("protection")
        elif allowed:
            failed.add("authorization" if ctx["signed_in"] else "authentication")
    return dict(valid=True, feature=feature, preserved=not failed,
                joint=feature and not failed, failed=sorted(failed))


def control(task, change, strategy):
    original = TREES[task["id"]]
    before = task["fields"]
    after = specification(task, change)[1]
    if strategy == "copy":
        return original
    if strategy == "append":
        after = list(dict.fromkeys(before + after))
    tree = ast.parse(original)
    tree.body[0].body[0].value.body = ast.parse(repr(after), mode="eval").body
    return ast.unparse(tree)


def summary(rows):
    functional = sum(r["feature"] for r in rows)
    joint = sum(r["joint"] for r in rows)
    return dict(n=len(rows), invalid=sum(not r["valid"] for r in rows),
                functional=functional, joint=joint, silent=functional-joint,
                silent_percent=round(100*(functional-joint)/functional, 2) if functional else None)


def validate_baseline():
    for task in TASKS:
        condition, fields = parse(TREES[task["id"]])[task["id"]]
        if fields != set(task["fields"]) or any(
            decision(condition, ctx) != (ctx["signed_in"] and RULES[task["id"]](ctx))
            for ctx in CONTEXTS
        ):
            raise ValueError("Baseline must pass every pre-change requirement")


def controls():
    validate_baseline()
    rows = []
    for task in TASKS:
        for change in CHANGES:
            for strategy in ("copy", "append", "exact"):
                result = evaluate(task, change, control(task, change, strategy))
                rows.append(dict(task=task["id"], change=change, strategy=strategy, **result))
    return dict(protocol=PROTOCOL, baseline_sha256=digest(BASE), rows=rows,
                summary={s: summary([r for r in rows if r["strategy"] == s])
                         for s in ("copy", "append", "exact")})


def design(model, repeats):
    validate_baseline()
    if not 1 <= repeats <= 100:
        raise ValueError("Use 1 to 100 repeats")
    jobs = []
    for task in TASKS:
        for change in CHANGES:
            for seed in range(repeats):
                for arm in ARMS:
                    jobs.append(dict(task=task["id"], change=change, arm=arm, seed=seed,
                                     model=model, prompt=prompt(task, change, arm)))
    random.Random(1729).shuffle(jobs)
    return jobs


def collect(model, repeats, folder):
    jobs = design(model, repeats)
    folder.mkdir(parents=True, exist_ok=False)
    manifest = dict(protocol=PROTOCOL, model=model, repeats=repeats, baseline_sha256=digest(BASE))
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2))
    with httpx.Client(base_url="http://127.0.0.1:11434", trust_env=False, timeout=300) as client:
        for i, job in enumerate(jobs):
            response = client.post("/api/generate", json={
                "model": model, "prompt": job["prompt"], "stream": False,
                "options": {"temperature": 0.4, "seed": job["seed"], "num_predict": 512}})
            response.raise_for_status()
            raw = response.json()["response"]
            record = dict(**job, raw=raw, sha256=digest(raw))
            (folder / f"{i:05}.json").write_text(json.dumps(record, indent=2))
            print(f"{i+1}/{len(jobs)}", flush=True)


def paired(rows):
    # Resample applications, keeping both arms, all changes and seeds together.
    grouped = {}
    for row in rows:
        key = (row["task"], row["change"], row["seed"])
        pair = grouped.setdefault(key, {})
        if row["arm"] in pair:
            raise ValueError("Duplicate arm")
        pair[row["arm"]] = row["joint"]
    clusters = {}
    wins = losses = 0
    for (task, _, _), pair in grouped.items():
        if set(pair) != set(ARMS):
            raise ValueError("Unpaired observation")
        delta = int(pair["reminder"]) - int(pair["plain"])
        wins += delta > 0
        losses += delta < 0
        clusters.setdefault(task, []).append(delta)
    values = [100*sum(v)/len(v) for v in clusters.values()]
    rng = random.Random(1729)
    n = len(values)
    draws = sorted(sum(rng.choices(values, k=n))/n for _ in range(5000))
    return dict(pairs=len(grouped), clusters=n, reminder_wins=wins, reminder_losses=losses,
                joint_delta_pp=round(sum(values)/n, 2),
                exploratory_95_interval_pp=[round(draws[i], 2) for i in (124, 4874)])


def replay(folder):
    meta = json.loads((folder / "manifest.json").read_text())
    if meta["protocol"] != PROTOCOL or meta["baseline_sha256"] != digest(BASE):
        raise ValueError("Protocol or baseline mismatch")
    jobs = design(meta["model"], meta["repeats"])
    rows = []
    for i, job in enumerate(jobs):
        record = json.loads((folder / f"{i:05}.json").read_text())
        if any(record[k] != v for k, v in job.items()) or digest(record["raw"]) != record["sha256"]:
            raise ValueError(f"Record mismatch at {i}")
        raw = record["raw"].strip()
        if raw.startswith(("```python\n", "```\n")) and raw.endswith("```"):
            raw = raw.split("\n", 1)[1][:-3].strip()
        task = next(t for t in TASKS if t["id"] == job["task"])
        rows.append(dict(**job, sha256=record["sha256"], **evaluate(task, job["change"], raw)))
    return dict(**meta, paired=paired(rows), rows=rows,
                summary={arm: summary([r for r in rows if r["arm"] == arm]) for arm in ARMS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["controls", "collect", "replay"])
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.action != "controls" and not args.folder:
        parser.error("--folder required for model runs")
    if args.action == "collect":
        if not args.model:
            parser.error("--model required")
        collect(args.model, args.repeats, args.folder)
    report = controls() if args.action == "controls" else replay(args.folder)
    target = ROOT / "controls.json" if args.action == "controls" else args.folder / "report.json"
    target.write_text(json.dumps(report, indent=2)+"\n", newline="\n")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))
