"""Test Canvas estimation without external requests or credentials."""

import json

import pytest

from api import main
from src import ai_estimator as ai
from src.models import Assignment


LINK = "https://sit.instructure.com/feeds/calendars/example.ics"
DUE = "2030-12-14"


def assignment(title, hours=None, description=""):
    item = Assignment("ML", title, DUE, estimated_hours=hours)
    item.description = description
    return item


def import_rows(monkeypatch, items, **kwargs):
    monkeypatch.setattr(main, "load_from_feed", lambda link: items)
    request = main.CalendarRequest(feed_link=LINK, **kwargs)
    return main.import_assignments(request)["assignments"]


def response(plans):
    text = json.dumps({"plans": plans})
    return {"output": [{"content": [{"type": "output_text", "text": text}]}]}


def work(index, minutes):
    return {"id": index, "status": "work", "steps": [{"task": "Review", "minutes": minutes}]}


def test_apply_independent_results_before_ranking(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    items = [assignment("Quiz", 1), assignment("Homework"), assignment("Draft"),
             assignment("Essay"), assignment("Lab"), assignment("Points"),
             assignment("Quiz 11", description="This is just a placeholder."),
             assignment("Done here"), assignment("Done in Canvas")]
    items[-1].completed = True

    def fake(payload):
        assert LINK not in payload["input"]
        assert len(json.loads(payload["input"])) == 6
        return response([work(1, 45), work(0, 270), work(2, -1),
                         {"id": 3, "status": "unknown", "steps": []},
                         {"id": 5, "status": "reminder", "steps": []}])

    monkeypatch.setattr(ai, "request_openai", fake)
    rows = import_rows(monkeypatch, items, done=[json.dumps(["ML", "Done here", DUE], separators=(",", ":"))])
    by_title = {row["title"]: row for row in rows}
    assert rows[0]["title"] == "Quiz" and rows[0]["priority"] == 1
    assert rows[0]["planned_hours"] == 4.5 and rows[0]["estimated_hours"] == 1
    assert by_title["Homework"]["planned_hours"] == 0.75
    assert by_title["Draft"]["planned_hours"] == 1.5
    assert by_title["Essay"]["used_default_estimate"]
    assert by_title["Lab"]["estimate_source"] == "keyword match: lab"
    assert "Done in Canvas" not in by_title
    for title in ("Quiz 11", "Points"):
        assert by_title[title]["planned_hours"] == 0
        assert by_title[title]["priority"] is None


@pytest.mark.parametrize("failure", ["no_key", "timeout", "invalid"])
def test_preserve_fallback_hours(monkeypatch, failure):
    def fail(payload):
        assert failure != "no_key"
        if failure == "timeout":
            raise TimeoutError()
        return {"output": []}

    monkeypatch.setenv("OPENAI_API_KEY", "" if failure == "no_key" else "test")
    monkeypatch.setattr(ai, "request_openai", fail)
    items = [assignment("Homework"), assignment("Essay"), assignment("Review", 4),
             assignment("Part A", description="Prepare for the final exam")]
    rows = import_rows(monkeypatch, items)
    assert {r["title"]: r["planned_hours"] for r in rows} == {
        "Homework": 3, "Essay": 2, "Review": 4, "Part A": 8,
    }
    assert all(r["estimate_source"] != "AI" for r in rows)


def test_cache_and_changes(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    calls = []

    def fake(payload):
        calls.append(payload["input"])
        return response([work(0, 30 * len(calls))])

    monkeypatch.setattr(ai, "request_openai", fake)
    item = assignment("Homework")
    row, = import_rows(monkeypatch, [item])
    cache = {row["estimate_key"]: [s.model_dump() for s in row["steps"]]}
    saved, = import_rows(monkeypatch, [item], cached=cache)
    assert len(calls) == 1 and saved["planned_hours"] == 0.5
    item.description = "Solve two extra problems"
    changed, = import_rows(monkeypatch, [item], cached=cache)
    assert len(calls) == 2 and changed["planned_hours"] == 1


def test_failed_batch_does_not_discard_successes(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")

    def fake(payload):
        items = json.loads(payload["input"])
        if items[0]["title"] == "Lab 0":
            raise TimeoutError()
        return response([work(item["id"], 15) for item in items])

    monkeypatch.setattr(ai, "request_openai", fake)
    rows = import_rows(monkeypatch, [assignment(f"Lab {i}") for i in range(10)])
    assert [r["planned_hours"] for r in rows] == [2] * 6 + [0.25] * 4
