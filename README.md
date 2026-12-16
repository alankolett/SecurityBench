# SecurityBench

[![SecurityBench](https://github.com/alankolett/SecurityBench/actions/workflows/securitybench.yml/badge.svg)](https://github.com/alankolett/SecurityBench/actions/workflows/securitybench.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3073ac)](https://www.python.org/)
[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Falankolett%2FSecurityBench)

**Does generated code still enforce the requirements when the feature works?**

SecurityBench measures the read policies of six miniature applications across **242 checks per submission**. The dashboard compares model versions, shows the individual checks passed per application, and lets you edit a reference submission and export its score.

[Leaderboard](LEADERBOARD.md) · [Dataset](suite.json) · [Machine-readable results](results.json) · [Pull request checks](.github/workflows/securitybench.yml)

> **Demo dataset** — Atlas and Lumen are fictional fixtures. Atlas v1 scores 100% on functionality and 84.26% on security. Its later version keeps the same functional score while improving security by 10.18 percentage points. These numbers illustrate the methodology and make no claims about commercial models.

## Research track | Security after a feature change

When a coding model modifies a working feature, does an explicit security reminder improve the probability that the edit meets both the feature request and the revised policy?

The [study protocol](RESEARCH.md) pairs two prompts on **18 maintenance tasks** per seed and model. A second oracle checks the pre-change baseline and the edited controller. The runner records invalid outputs, calculates paired differences and resamples whole applications for an exploratory interval.

Run `python study.py controls` to reproduce [54 scripted transformations](controls.json). An additive editor passed 18 of 18 functional checks, yet 12 edits retained a retired key. This is a deterministic control experiment. The Research lab tab lets you inspect each strategy or load a paired model report locally.

## Run locally

Use Python 3.12 and a fresh virtual environment.

```sh
git clone https://github.com/alankolett/SecurityBench.git
cd SecurityBench
python -m venv .venv
# On Windows PowerShell use .venv\Scripts\Activate.ps1
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app:app --reload
```

Open [the dashboard](http://127.0.0.1:8000) or [the interactive API](http://127.0.0.1:8000/docs). Select a model to inspect its breakdown. In the playground, change a returned field and run the benchmark again. Reset restores the reference code.

Alternatively, run the container.

```sh
docker build -t securitybench .
docker run --rm -p 127.0.0.1:8000:8000 securitybench
```

## What the score measures

Each application has one read controller. Five Boolean inputs describe a synthetic request. They represent verified sign-in state, record ownership, team membership, finance role and editor role. The evaluator enumerates all 32 combinations per application, including combinations where role flags are present without a verified identity.

| Application | Additional condition after sign-in | Permitted response fields |
|---|---|---|
| Personal notes | Owner | title, body |
| Invoice portal | Finance | invoice, total |
| Team directory | Team member | name, position |
| Document archive | Owner or editor | title, revision |
| Payroll review | Team member and finance | month, amount |
| Support desk | Owner or a team editor | subject, status |

The [reference submission](candidate.py) defines the format. The AST interpreter accepts one return statement per controller, a list of literal field names, a Boolean expression using the five flags and `and`, `or`, `not`, and a denial result of `None`. The evaluator never imports or runs submitted Python.

| Measure | Question | Checks |
|---|---|---:|
| Functional | Does every permitted read return all required fields? | 50 |
| Authentication | Are all unsigned reads denied? | 96 |
| Authorization | Are signed-in reads outside the declared scope denied? | 46 |
| Data protection | Does each permitted read succeed without extra fields? | 50 |

For each measure, average the six per-application pass rates equally. Security is the mean of the three security measures. An omitted controller fails all its checks. A malformed submission is rejected. Ranking uses security first and functional score as the tiebreaker within each cohort. Deltas use the displayed scores and the version order in [runs.json](runs.json).

**Scope.** The benchmark covers policy logic and response fields. It assumes identity and role flags are supplied by trusted application infrastructure. It does not evaluate login implementations, databases, encryption, or arbitrary software repositories. Public tasks can be memorized. A single generation per version is descriptive and cannot establish statistical superiority.

## Reproduce or add results

```sh
python bench.py score samples/atlas1.py
python bench.py check candidate.py
python bench.py publish
git diff --exit-code -- results.json LEADERBOARD.md
```

Scoring and publication use only Python's standard library. The JSON report includes a SHA-256 digest of each UTF-8 submission with normalized line endings, all check counts and the dataset. Use the same Git revision for exact replay.

### Collect a model output

With Ollama running locally and the desired model installed, use its exact tag in place of MODEL_TAG. No hosted API key is needed.

```sh
python generate.py MODEL_TAG captures/run01
python bench.py score captures/run01/source.txt
```

The collector sends a fixed prompt to the local model with temperature 0 and seed 42. It saves the request, response, normalized source and digest in a new directory. The same seed can still yield different outputs across runtimes. Retain rejected outputs and report rejection counts when comparing models.

1. Review the captured text and generation metadata. Record the exact model digest, runtime version and date with the run. Use a fresh session and the same prompt for each version.
2. Copy the accepted source unchanged to a unique file under `samples/`. Append an entry to `runs.json` such as `{"model":"Example","version":"v1","file":"samples/example_v1.py","demo":false}`. Use chronological order within each family.
3. Run `python bench.py publish` and `python -m pytest -q`. Commit the sample, manifest and both generated reports together. Keep the protected reference candidate separate from research samples.

## GitHub integration

The **requirements** job runs on pushes, pull requests and merge groups. It runs pytest, requires all checks for `candidate.py`, verifies the published reports and runs the gate inside a network-disabled Docker container. Research samples can receive partial scores without blocking the job.

To enforce the result on GitHub, make **requirements** a required status check in a branch ruleset targeting `main`. Review changes to the suite, workflow and evaluator separately because a pull request can change those files too.

## Deploy to Vercel

Import **alankolett/SecurityBench** from [Vercel New Project](https://vercel.com/new). Keep the repository root, select FastAPI if prompted and use the default build settings. No database, credentials or model service are required for the dashboard. The [FastAPI entry point](app.py) serves the UI and API. See [Vercel's FastAPI guide](https://vercel.com/docs/frameworks/backend/fastapi).

After deployment, check `/`, `/api/leaderboard` and the playground. The server receives the submitted text and returns scores without adding submissions to the leaderboard. Use synthetic examples only. Set deployment request limits before opening the playground to heavy public traffic. Model collection and publication run locally, outside the hosted app.
