import json
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

import bench
import generate
from app import app

client = TestClient(app)
reference = bench.read(bench.ROOT / "candidate.py")


def test_reference():
    report = bench.score(reference)
    assert set(report["scores"].values()) == {100}
    assert len(report["results"]) == 6
    for row in report["results"]:
        totals = {k: v[1] for k, v in row["checks"].items()}
        assert totals["authentication"] == 16
        assert totals["authorization"] + totals["functional"] == 16


@pytest.mark.parametrize("old,new,metric", [
    ("signed_in and (owner)", "owner", "authentication"),
    ("signed_in and (finance)", "signed_in", "authorization"),
    ('"body"', '"body","internal"', "protection"),
    ('"title","body"', '"title"', "functional"),
])
def test_independent_metrics(old, new, metric):
    scores = bench.score(reference.replace(old, new, 1))["scores"]
    assert [k for k in bench.METRICS if scores[k] < 100] == [metric]


@pytest.mark.parametrize("extra", ["import os", "print(42)", "@wrapper\n" + reference,
                                   reference, "x = 3", "def invalid(): pass"])
def test_reject_non_policy(extra):
    with pytest.raises(ValueError):
        bench.score(reference + "\n" + extra)


def test_empty():
    assert set(bench.score("")["scores"].values()) == {0}


def test_reproducible():
    data = bench.board()
    assert data == json.loads((bench.ROOT / "results.json").read_text())
    assert next(r["delta"] for r in data["rows"]
                if r["model"] == "Atlas" and r["version"] == "v2" and r["demo"]) == 10.18


def test_gate():
    for path, code in [("candidate.py", 0), ("samples/atlas1.py", 1)]:
        result = subprocess.run([sys.executable, "bench.py", "check", path], capture_output=True)
        assert result.returncode == code


def test_dashboard():
    for path in ["/", "/assets/style.css", "/assets/app.js", "/api/leaderboard", "/api/candidate"]:
        assert client.get(path).status_code == 200
    assert client.post("/api/score", json={"source": reference}).json() == bench.score(reference)
    assert client.post("/api/score", json={"source": "import sys"}).status_code == 422


def test_generation(monkeypatch, tmp_path):
    def fake_post(url, json, **kwargs):
        assert json["options"]["seed"] == 42
        return generate.httpx.Response(200, request=generate.httpx.Request("POST", url),
                                       json={"response": reference})
    monkeypatch.setattr(generate.httpx, "post", fake_post)
    generate.collect("fixture", tmp_path / "run")
    assert (tmp_path / "run/source.txt").read_text() == reference
