import pytest

from src.canvas_data import Assignment, load_from_csv, load_from_feed

def test_create_assignment():
    a = Assignment("Machine Learning", "Homework 5", "2026-12-02", 3)
    assert a.course == "Machine Learning"
    assert a.title == "Homework 5"
    assert a.estimated_hours == 3


def test_no_hours_given():
    a = Assignment("Machine Learning", "Homework 5", "2026-12-02")
    assert a.estimated_hours is None


def test_same_assignments_are_equal():
    a = Assignment("ML", "HW1", "2026-12-02")
    b = Assignment("ML", "HW1", "2026-12-02")
    assert a == b


def test_wrong_date_format():
    with pytest.raises(ValueError):
        Assignment("ML", "HW1", "12/02/2026")


def test_negative_hours():
    with pytest.raises(ValueError):
        Assignment("ML", "HW1", "2026-12-02", -2)


def test_empty_title():
    with pytest.raises(ValueError):
        Assignment("ML", "", "2026-12-02")


def test_load_sample_csv():
    assignments = load_from_csv("data/sample_assignments.csv")
    assert len(assignments) == 10


def test_missing_csv_file():
    assert load_from_csv("data/no_file.csv") == []


def test_load_sample_feed():
    assignments = load_from_feed("data/sample_calendar.ics")
    assert len(assignments) == 4


def test_missing_feed_file():
    assert load_from_feed("data/no_file.ics") == []