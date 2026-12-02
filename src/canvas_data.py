import csv
import urllib.request
from icalendar import Calendar
from datetime import date, datetime

class Assignment:
    """One assignment: its course, title, due date and estimated hours."""

    def __init__(self, course, title, due_date, estimated_hours=None, completed=False):
        """Create an assignment and check that the values are valid."""
        if not course or not title:
            raise ValueError("Course and title cannot be empty")

        self.course = course.strip()
        self.title = title.strip()
        self.due_date = to_date(due_date)
        self.estimated_hours = to_hours(estimated_hours)
        self.completed = completed

    def to_dict(self):
        """Return the assignment as a dictionary (used when saving to a file)."""
        return {
            "course": self.course,
            "title": self.title,
            "due_date": self.due_date.isoformat(),
            "estimated_hours": self.estimated_hours,
            "completed": self.completed,
        }

    def __str__(self):
        """Show the assignment in a readable way."""
        if self.estimated_hours is None:
            hours = "no estimate"
        else:
            hours = f"{self.estimated_hours} hours"
        return f"{self.course}: {self.title} (due {self.due_date}, {hours})"

    def __eq__(self, other):
        """Two assignments are the same if course, title and due date match."""
        return (self.course, self.title, self.due_date) == (other.course, other.title, other.due_date)


def to_date(value):
    """Turn a 'YYYY-MM-DD' string into a date. Raises ValueError if it's not valid."""
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        raise ValueError(f"Invalid date: {value} (use YYYY-MM-DD)")


def to_hours(value):
    """Turn the estimated hours into a number. Empty means no estimate (None)."""
    if value is None or str(value).strip() == "":
        return None
    try:
        hours = float(value)
    except ValueError:
        raise ValueError(f"Estimated hours must be a number, got: {value}")
    if hours < 0:
        raise ValueError("Estimated hours cannot be negative")
    return hours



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

        assignment = Assignment(course, title, due)
        if assignment not in assignments:
            assignments.append(assignment)
    return assignments


def load_assignments(feed_link=None):
    """Main function the rest of the project uses to get assignments.

    If a Canvas feed link is given, load from Canvas.
    If not (or if Canvas fails), use the sample data so the program still works.
    """
    if feed_link:
        assignments = load_from_feed(feed_link)
        if assignments:
            return assignments
        print("Using sample data instead.")
    return load_from_csv("data/sample_assignments.csv")


if __name__ == "__main__":
    for assignment in load_assignments():
        print(assignment)