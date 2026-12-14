import csv
import urllib.request
from icalendar import Calendar
from datetime import datetime

from src.models import Assignment
from src.syllabus import add_syllabus

SAMPLE_FILE = "data/sample_assignments.csv"


def load_from_csv(path):
    """Read assignments from a CSV file. Rows with bad data are skipped."""
    try:
        with open(path, newline="") as file:
            rows = list(csv.DictReader(file))
    except FileNotFoundError:
        print(f"Could not find the file: {path}")
        return []

    assignments = []
    for row in rows:
        try:
            assignment = Assignment(row["course"], row["title"], row["due_date"],
                                    row["estimated_hours"], row["completed"] == "true")
        except ValueError as error:
            print(f"Skipping a row: {error}")
            continue
        if assignment not in assignments:
            assignments.append(assignment)
    return assignments


def load_from_feed(link_or_file):
    """Read assignments from a Canvas Calendar Feed link or a downloaded .ics file."""
    try:
        if link_or_file.startswith("http"):
            text = urllib.request.urlopen(link_or_file).read()
        else:
            text = open(link_or_file, "rb").read()
        calendar = Calendar.from_ical(text)
    except Exception as error:
        print(f"Could not read the calendar feed: {error}")
        return []

    assignments = []
    for event in calendar.walk("VEVENT"):
        if "assignment" not in str(event.get("UID")):
            continue

        summary = str(event.get("SUMMARY"))
        if "[" not in summary:
            continue
        title, course = summary.rsplit("[", 1)
        course = course.rstrip("]")

        due = event.get("DTSTART").dt
        if isinstance(due, datetime):
            due = due.astimezone().date()

        # A past deadline alone does not indicate a submission.
        completed = (
            str(event.get("STATUS", "")).upper() == "COMPLETED"
            or bool(event.get("COMPLETED"))
            or str(event.get("PERCENT-COMPLETE", "")) == "100"
        )
        assignment = Assignment(course, title, due, completed=completed)
        assignment.description = str(event.get("DESCRIPTION", "")).strip()
        if assignment not in assignments:
            assignments.append(assignment)
    return assignments


def load_assignments(feed_link=None, syllabi=None):
    """Main function the rest of the project uses to get all the Student's assignments.

    If a Canvas feed link is given, load from Canvas.
    If not (or if Canvas fails), use the sample data so the program still works.
    Each syllabus adds grade weights and any assignments that aren't on Canvas.
    """
    assignments = []
    if feed_link:
        assignments = load_from_feed(feed_link)
        if not assignments:
            print("Using sample data instead.")
    if not assignments:
        assignments = load_from_csv(SAMPLE_FILE)

    if syllabi:
        for course, syllabus_path in syllabi.items():
            add_syllabus(assignments, course, syllabus_path)
    return assignments



if __name__ == "__main__":
    for assignment in load_assignments():
        print(assignment)