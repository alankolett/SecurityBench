from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from bench import ROOT, board, read, score

app = FastAPI(title="SecurityBench", version="1.0")
app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")


class Submission(BaseModel):
    source: str = Field(max_length=16000)


@app.get("/")
def dashboard():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/api/leaderboard")
def leaderboard():
    return board()


@app.get("/api/controls")
def controls():
    return FileResponse(ROOT / "controls.json")


@app.get("/api/candidate")
def candidate():
    return {"source": read(ROOT / "candidate.py")}


@app.post("/api/score")
def evaluate(submission: Submission):
    try:
        return score(submission.source)
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        raise HTTPException(422, "Invalid policy. Check the function signatures and return format.") from None
