from src.canvas_data import load_from_csv
from src.syllabus import add_syllabus, find_weights, read_syllabus_text

def test_find_weights():
    text = read_syllabus_text("data/sample_syllabus.txt")
    weights = find_weights(text)
    assert weights["Homework"] == 20
    assert weights["Exams"] == 40


def test_read_syllabus_pdf():
    text = read_syllabus_text("data/sample_syllabus.pdf")
    assert "Homework" in text


def test_syllabus_adds_missing_assignments():
    assignments = load_from_csv("data/sample_assignments.csv")
    add_syllabus(assignments, "Machine Learning", "data/sample_syllabus.txt")
    titles = [a.title for a in assignments]
    assert "Midterm 2" in titles


def test_canvas_date_is_kept():
    assignments = load_from_csv("data/sample_assignments.csv")
    add_syllabus(assignments, "Machine Learning", "data/sample_syllabus.txt")
    quiz = assignments[1]
    assert quiz.title == "Quiz 4"
    assert quiz.due_date.day == 4


def test_missing_syllabus_file():
    assert read_syllabus_text("data/no_file.txt") == ""