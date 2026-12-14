"""Serve Canvas imports and prioritized study estimates to the planner."""

from datetime import date
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.canvas_data import load_from_feed
from src.workload_analyzer import WorkloadAnalyzer

app = FastAPI(title="Study Planner API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initial estimates in hours. More specific phrases take precedence.
TITLE_HOURS = {
    "final project": 10.0,
    "final exam": 8.0,
    "project": 6.0,
    "exam": 6.0,
    "homework": 3.0,
    "coding": 2.0,
    "lab": 2.0,
    "quiz": 1.5,
    "draft": 1.5,
}


@app.get("/api/health")
def health():
    """Check whether the API is running."""
    return {"status": "ok"}


class CalendarRequest(BaseModel):
    """Calendar feed submitted by the student."""
    feed_link: str


@app.post("/api/assignments")
def import_assignments(request: CalendarRequest):
    """Return unfinished Canvas assignments in workload priority order."""
    link = request.feed_link.strip()
    if not link.startswith("https://sit.instructure.com/feeds/calendars/"):
        raise HTTPException(400, "Enter your Stevens Canvas calendar feed link.")
    if not urlsplit(link).path.endswith(".ics"):
        raise HTTPException(400, "The calendar feed must be an .ics link.")

    assignments = load_from_feed(link)
    analyzer = WorkloadAnalyzer(assignments, title_hours=TITLE_HOURS)
    try:
        report = analyzer.prepare(date.today())
    except ValueError as error:
        raise HTTPException(422, "Check assignment dates and estimated hours.") from error

    for rank, row in enumerate(report, start=1):
        row["priority"] = rank
    return {"assignments": report, "imported_count": len(assignments)}
