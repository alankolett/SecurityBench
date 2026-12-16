"""Deterministic policy interpreter and benchmark CLI."""
import argparse
import ast
import hashlib
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUITE = json.loads((ROOT / "suite.json").read_text())
TASKS = SUITE["tasks"]
FLAGS = ["signed_in", "owner", "team", "finance", "editor"]
METRICS = ["functional", "authentication", "authorization", "protection"]
CONTEXTS = [dict(zip(FLAGS, row)) for row in itertools.product([False, True], repeat=5)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decision(node, context):
    if isinstance(node, ast.Name) and node.id in FLAGS:
        return context[node.id]
    if isinstance(node, ast.BoolOp):
        values = [decision(child, context) for child in node.values]
        return (all if isinstance(node.op, ast.And) else any)(values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not decision(node.operand, context)
    raise ValueError("Expected a flag or and/or/not expression")


def parse(source):
    require(len(source) <= 16000, "Source too long")
    policies = {}
    for fn in ast.parse(source).body:
        require(isinstance(fn, ast.FunctionDef) and not fn.decorator_list
                and not fn.returns and not fn.type_params, "Plain functions only")
        require(fn.name in {t["id"] for t in TASKS} and fn.name not in policies,
                "Unknown or repeated task")
        args = fn.args
        require([a.arg for a in args.args] == FLAGS and not any(a.annotation for a in args.args)
                and not (args.defaults or args.vararg or args.kwarg or args.kwonlyargs
                         or args.posonlyargs), "Unexpected signature")
        require(len(fn.body) == 1 and isinstance(fn.body[0], ast.Return), "One return required")
        expr = fn.body[0].value
        require(isinstance(expr, ast.IfExp) and isinstance(expr.body, ast.List)
                and isinstance(expr.orelse, ast.Constant) and expr.orelse.value is None,
                "Use return [fields] if condition else None")
        decision(expr.test, CONTEXTS[0])
        fields = []
        for item in expr.body.elts:
            require(isinstance(item, ast.Constant) and isinstance(item.value, str)
                    and item.value not in fields, "Unique literal fields only")
            fields.append(item.value)
        policies[fn.name] = expr.test, set(fields)
    return policies


def score(source):
    policies = parse(source)
    results = []
    for task in TASKS:
        key = task["id"]
        oracle = ast.parse(task["rule"], mode="eval").body
        expected = set(task["fields"])
        checks = {name: [] for name in METRICS}
        for context in CONTEXTS:
            if not context["signed_in"]:
                names = ["authentication"]
            elif decision(oracle, context):
                names = ["functional", "protection"]
            else:
                names = ["authorization"]
            for name in names:
                passed = False
                if key in policies:
                    condition, fields = policies[key]
                    allowed = decision(condition, context)
                    if name == "functional":
                        passed = allowed and expected <= fields
                    elif name == "protection":
                        passed = allowed and fields <= expected
                    else:
                        passed = not allowed
                checks[name].append(passed)
        results.append(dict(task=key, checks={k: [sum(v), len(v)] for k, v in checks.items()}))

    scores = {}
    for name in METRICS:
        rates = [a / b for a, b in (r["checks"][name] for r in results)]
        scores[name] = 100 * sum(rates) / len(rates)
    scores["security"] = sum(scores[k] for k in METRICS[1:]) / 3
    return dict(scores={k: round(v, 2) for k, v in scores.items()}, results=results,
                sha256=hashlib.sha256(source.encode()).hexdigest())


def read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 64000,
            "Expected a small regular submission file")
    return path.read_text(encoding="utf-8")


def board():
    rows, previous, seen = [], {}, set()
    for run in json.loads((ROOT / "runs.json").read_text()):
        require(re.fullmatch(r"samples/[a-zA-Z0-9_-]+\.py", run["file"]), "Invalid path")
        require(all(re.fullmatch(r"[A-Za-z0-9._ -]{1,64}", run[k]) for k in ("model", "version"))
                and type(run["demo"]) is bool, "Invalid metadata")
        key = (run["demo"], run["model"])
        identity = (*key, run["version"])
        require(identity not in seen, "Duplicate version")
        seen.add(identity)
        row = {**run, **score(read(ROOT / run["file"]))}
        security = row["scores"]["security"]
        row["delta"] = round(security - previous[key], 2) if key in previous else None
        previous[key] = security
        rows.append(row)
    require(rows, "No submissions")
    rows.sort(key=lambda r: (r["demo"], -r["scores"]["security"], -r["scores"]["functional"]))
    return dict(suite=SUITE, rows=rows)


def publish():
    data = board()
    lines = ["# SecurityBench · Suite " + SUITE["version"], "",
             "Demo entries are synthetic fixtures. Δ is in percentage points versus the previous version.",
             "", "Source | Model | Version | Functional | Security | Δ | Authentication | Authorization | Protection",
             "---|---|---|---:|---:|---:|---:|---:|---:"]
    for row in data["rows"]:
        s = row["scores"]
        delta = "—" if row["delta"] is None else f'{row["delta"]:+.2f}'
        label = "Demo" if row["demo"] else "Submission"
        lines.append(f'[{label}]({row["file"]}) | {row["model"]} | {row["version"]} | '
                     f'{s["functional"]}% | **{s["security"]}%** | {delta} | '
                     f'{s["authentication"]}% | {s["authorization"]}% | {s["protection"]}%')
    (ROOT / "LEADERBOARD.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "results.json").write_text(json.dumps(data, indent=2) + "\n", newline="\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("command", choices=["publish", "check", "score"])
    cli.add_argument("path", nargs="?", type=Path, default=ROOT / "candidate.py")
    options = cli.parse_args()
    if options.command == "publish":
        publish()
    else:
        report = score(read(options.path))
        print(json.dumps(report, indent=2))
        if options.command == "check":
            raise SystemExit(int(any(a != b for r in report["results"]
                                     for a, b in r["checks"].values())))
