from urllib.parse import urlsplit

from pydantic import BaseModel

from src.canvas_data import load_from_feed
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Study Planner API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"status": "ok"}


class CalendarRequest(BaseModel):
    """Calendar feed submitted by the student."""
    feed_link: str


@app.post("/api/assignments")
def import_assignments(request: CalendarRequest):
    """Read assignments from a Stevens Canvas calendar feed."""
    link = request.feed_link.strip()
    if not link.startswith("https://sit.instructure.com/feeds/calendars/"):
        raise HTTPException(400, "Enter your Stevens Canvas calendar feed link.")

    if not urlsplit(link).path.endswith(".ics"):
        raise HTTPException(400, "The calendar feed must be an .ics link.")

    return {"assignments": load_from_feed(link)}