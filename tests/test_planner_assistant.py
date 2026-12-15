"""Regression checks for study session placement and assistant requests."""

import json

from src import planner_assistant as planner


def week():
    """Create a synthetic week with one Sunday session and one free Friday slot."""
    return planner.Question(
        message="Clear Sunday", monday="2026-12-14", today="2026-12-14", now=480,
        windows=[dict(day=4, start=540, end=660), dict(day=6, start=540, end=660)],
        sessions=[dict(day=6, start=540, end=630, item=0)],
        work=[dict(title="Review", due="2026-12-21", minutes=90)],
    )


def test_clear_preserves_minutes_and_only_previews():
    """Preserve duration and keep the original data intact until confirmation."""
    question = week()
    proposal = planner.answer(question)["proposal"]
    assert question.sessions[0].day == 6
    assert proposal["sessions"] == [planner.Session(day=4, start=540, end=630, item=0)]
    assert proposal["excluded"] == [6]


def test_insufficient_space_blocks_moves():
    """Reject moves that would lose work or collide with an existing block."""
    question = week()
    question.sessions.append(planner.Session(day=4, start=540, end=600, item=0))
    assert "proposal" not in planner.answer(question)


def test_deadlines_and_past_time():
    """Avoid both a past Friday and a Sunday deadline with no known time."""
    question = week()
    question.sessions = []
    question.today = question.monday + planner.timedelta(days=5)
    question.work[0].due = question.monday + planner.timedelta(days=6)
    assert "proposal" not in planner.propose(question)


def test_tool_uses_local_allocator(monkeypatch):
    """Only the Python planner chooses actual times for a natural language move."""
    question = week()
    question.message = "Could I spend Sunday with my family instead?"
    tool = dict(type="function_call", name="preview_week", arguments=json.dumps({"action":"Sunday"}))
    monkeypatch.setattr(planner, "request_openai", lambda payload: {"output":[tool]})
    assert planner.answer(question)["proposal"]["added"][0].day == 4


def test_tutor_does_not_modify_the_week(monkeypatch):
    """Make sure tutoring receives the chosen assignment and returns only text."""
    question = week()
    question.assignment = planner.StudyRequest(title="Review", description="Practice division")
    question.message = "Explain the first step"

    def fake_response(payload):
        """Simulate a provider reply without an API key or external request."""
        assert "Practice division" in payload["input"]
        return {"output":[{"type":"message","content":[{"type":"output_text", "text":"Identify the divisor."}]}]}

    monkeypatch.setattr(planner, "request_openai", fake_response)
    assert planner.answer(question) == {"reply":"Identify the divisor."}


def test_priority_reply_skips_zero_work_and_distinguishes_courses():
    """Keep similarly named tasks distinct and convert minutes to readable units."""
    q = week()
    q.message = "What should I prioritize?"
    q.work = [
        planner.Work(title="In-class quiz", minutes=0, due=q.today),
        planner.Work(title="Homework", minutes=45, due="2026-12-16"),
        planner.Work(title="Final exam", course="ML", minutes=360, due="2026-12-16"),
        planner.Work(title="Final exam", course="Stats", minutes=480, due="2026-12-19"),
        planner.Work(title="Project", minutes=90, due="2026-12-20"),
    ]
    assert planner.answer(q)["reply"].splitlines() == [
        "1. Final exam (ML) · due Dec 16 · ~6h",
        "2. Homework · due Dec 16 · ~45m",
        "3. Final exam (Stats) · due Dec 19 · ~8h",
    ]


def test_placeholders_skip_estimating(monkeypatch):
    """Detect Canvas placeholders even with HTML or alternate spelling."""
    from src import ai_estimator as ai

    def unexpected_call(payload):
        """Flag any external request for an explicit placeholder."""
        raise AssertionError("Unnecessary API call")

    monkeypatch.setattr(ai, "request_openai", unexpected_call)
    for text in ("This is just a place holder.", "<p>This is a&nbsp;placeholder.</p>", "For grading only"):
        result = ai.estimate_with_ai(ai.StudyRequest(title="Quiz", description=text))
        assert result["is_reminder"] and result["planned_hours"] == 0 and not result["steps"]
    for text in ("This is not a placeholder", "Use a placeholder in your code",
                 "Placeholder for quiz. Prepare chapters 1–3.", ""):
        assert not ai.is_reminder("Quiz", text)


def test_grade_entry_without_linking_verb():
    """Keep a points placeholder out of priorities unless it assigns work."""
    from src.ai_estimator import is_reminder

    description = "This just a place holder for the points awarded for weekly in-class quizzes."
    assert is_reminder("In-class Quiz 11", description)
    assert not is_reminder("In-class Quiz 11", description + " Prepare chapters 1 and 2.")
