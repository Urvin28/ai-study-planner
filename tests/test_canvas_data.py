from src.canvas_data import load_assignments, load_from_csv, load_from_feed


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

def test_no_link_uses_sample_data():
    assert len(load_assignments()) == 10


def test_load_with_syllabus():
    syllabi = {"Machine Learning": "data/sample_syllabus.txt"}
    assignments = load_assignments(syllabi=syllabi)
    titles = [a.title for a in assignments]
    assert "Midterm 2" in titles
    assert assignments[0].weight == 20

def test_feed_reads_description():
    assignments = load_from_feed("data/sample_calendar.ics")
    assert assignments[0].description == "Answer questions 1-4 from Chapter 6 and submit a PDF."
