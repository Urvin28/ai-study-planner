"""Serve Canvas imports and prioritized study estimates to the planner."""

from datetime import date
from hashlib import sha256
import json
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.ai_estimator import (
    StudyRequest, estimate_batches, estimate_with_ai, is_reminder, reminder_fields, study_fields,
)
from src.planner_assistant import Question, answer
from src.canvas_data import load_from_feed
from src.workload_analyzer import WorkloadAnalyzer

app = FastAPI(title="Study Planner API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fallback estimates in hours. More specific phrases take precedence.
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
    cached: dict[str, list] = Field(default_factory=dict)
    done: set[str] = Field(default_factory=set)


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

    descriptions = {
        (a.course, a.title, str(a.due_date)): getattr(a, "description", "") or ""
        for a in assignments
    }
    pending = []
    for row in report:
        row["description"] = descriptions.get((row["course"], row["title"], row["due_date"]), "")
        if is_reminder(row["title"], row["description"]):
            row.update(reminder_fields())
            continue

        # Keep the analyzer's hours until a valid AI result is available.
        identity = json.dumps([row["course"].strip(), row["title"].strip(), row["due_date"]],
                              ensure_ascii=False, separators=(",", ":"))
        key = sha256((identity + row["description"]).encode()).hexdigest()
        row["estimate_key"] = key
        if key in request.cached:
            try:
                row.update(study_fields(request.cached[key]))
                continue
            except ValueError:
                pass  # Discard an invalid saved plan and try a fresh estimate.
        if identity not in request.done:
            pending.append(row)

    estimate_batches(pending)
    report.sort(key=lambda row: (
        row.get("is_reminder", False), row["is_overdue"], row["due_date"], -row["planned_hours"]
    ))
    for rank, row in enumerate(report, start=1):
        row["priority"] = None if row.get("is_reminder") else rank
    return {"assignments": report, "imported_count": len(assignments)}


@app.post("/api/estimate")
def estimate_assignment(request: StudyRequest):
    """Support older clients that still request single estimates."""
    try:
        return estimate_with_ai(request)
    except RuntimeError as error:
        raise HTTPException(503, str(error)) from error
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise HTTPException(502, "AI unavailable. Check your API key, billing and connection.") from error


@app.post("/api/assistant")
def study_assistant(request: Question):
    """Return tutoring advice or a preview. The client owns calendar changes."""
    try:
        return answer(request)
    except RuntimeError as error:
        raise HTTPException(503, str(error)) from error
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise HTTPException(502, "Could not process this request. Check the planner and API connection.") from error
