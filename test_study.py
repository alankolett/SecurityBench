import json

import pytest

import study
from test_bench import client


def test_controls():
    result = study.controls()
    assert result == client.get("/api/controls").json()
    assert len(result["rows"]) == 54
    assert result["summary"]["append"]["silent"] == 12
    assert result["summary"]["exact"]["joint"] == 18
    assert result["summary"]["copy"]["joint"] == 0


def test_distinct_failure_modes():
    task = study.TASKS[0]
    original = study.control(task, "extend", "exact")
    invalid = study.evaluate(task, "extend", "invalid")
    assert not invalid["valid"] and invalid["preserved"] is None
    result = study.evaluate(task, "extend", original.replace("signed_in and ", ""))
    assert result["feature"] and result["failed"] == ["authentication"]
    assert study.summary([invalid])["silent_percent"] is None


def test_pairs():
    rows = [dict(task="app", seed=0, change="extend", arm=a, joint=a=="reminder")
            for a in study.ARMS]
    assert study.paired(rows)["joint_delta_pp"] == 100
    with pytest.raises(ValueError):
        study.paired(rows[:1])
    with pytest.raises(ValueError):
        study.paired(rows+rows)


def test_full_replay(tmp_path, monkeypatch):
    jobs = study.design("stub", 1)
    assert len(jobs) == 36
    assert jobs == study.design("stub", 1)

    def post(self, path, json):
        job = next(j for j in jobs if j["prompt"] == json["prompt"])
        task = next(t for t in study.TASKS if t["id"] == job["task"])
        code = study.control(task, job["change"], "exact" if job["arm"] == "reminder" else "append")
        return study.httpx.Response(200, request=study.httpx.Request("POST", "http://localhost"),
                                    json={"response": code})

    monkeypatch.setattr(study.httpx.Client, "post", post)
    folder = tmp_path / "experiment"
    study.collect("stub", 1, folder)
    report = study.replay(folder)
    assert report["paired"]["reminder_wins"] == 12
    assert report["paired"]["joint_delta_pp"] == 66.67
    first = folder / "00000.json"
    data = json.loads(first.read_text())
    data["raw"] = ""
    first.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        study.replay(folder)
