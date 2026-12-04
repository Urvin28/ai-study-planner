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
        self.description = ""
        self.weight = None

    def to_dict(self):
        """Return the assignment as a dictionary (used when saving to a file)."""
        return {
            "course": self.course,
            "title": self.title,
            "due_date": self.due_date.isoformat(),
            "estimated_hours": self.estimated_hours,
            "completed": self.completed,
            "description": self.description,
            "weight": self.weight,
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