from datetime import date
from pypdf import PdfReader
from src.models import Assignment

ASSIGNMENT_TYPES = {
    "project": ["project"],
    "lab": ["lab"],
    "quiz": ["quiz"],
    "exam": ["exam", "midterm"],
    "homework": ["homework", "hw", "problem set"],
}

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def add_syllabus(assignments, course, syllabus_path):
    """Use a course syllabus to add missing items and give assignments their grade weight.

    1. Assignments in the syllabus that aren't on Canvas are added (any type).
       If Canvas already has one with the same name, the Canvas date is kept,
       because Canvas is more up to date than the syllabus.
    2. Each assignment gets the weight of its category, e.g. "Homework 5" gets "Homework 20%".
    """
    text = read_syllabus_text(syllabus_path)

    # 1. Add items that are in the syllabus but not on Canvas
    canvas_titles = [a.title.lower() for a in assignments if a.course == course]
    for title, due_date in find_syllabus_dates(text):
        if title.lower() not in canvas_titles:
            assignments.append(Assignment(course, title, due_date))
            canvas_titles.append(title.lower())

    # 2. Give each assignment in this course its grade weight
    weights = find_weights(text)
    for assignment in assignments:
        if assignment.course != course:
            continue
        assignment_type = get_type(assignment.title)
        for category, percent in weights.items():
            if assignment_type is not None and get_type(category) == assignment_type:
                assignment.weight = percent
    return assignments


def get_type(text):
    """Return the kind of assignment ("exam", "homework", ...) or None if unknown."""
    text = text.lower()
    for assignment_type, words in ASSIGNMENT_TYPES.items():
        for word in words:
            if word in text:
                return assignment_type
    return None

def read_syllabus_text(path):
    """Return all the text from a syllabus (PDF or text file), or "" if it can't be read."""
    try:
        if path.lower().endswith(".pdf"):
            pages = PdfReader(path).pages
            return "\n".join(page.extract_text() for page in pages)
        with open(path) as file:
            return file.read()
    except Exception as error:
        print(f"Could not read the syllabus: {error}")
        return ""


def find_weights(text):
    """Find grade weights: lines that end with a percent"""
    weights = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.endswith("%") or " " not in line:
            continue
        name, percent = line.rsplit(" ", 1)
        try:
            weights[name.strip(" .:-")] = float(percent[:-1])
        except ValueError:
            continue
    return weights

def find_syllabus_dates(text):
    """Find assignments with a date in the syllabus"""
    found = []
    for line in text.splitlines():
        if ":" not in line:
            continue
        title, when = line.split(":", 1)
        if get_type(title) is None:
            continue
        words = when.replace(",", " ").split()
        if len(words) < 2 or words[0][:3].lower() not in MONTHS or not words[1].isdigit():
            continue
        month = MONTHS.index(words[0][:3].lower()) + 1
        found.append((title.strip(), date(date.today().year, month, int(words[1]))))
    return found