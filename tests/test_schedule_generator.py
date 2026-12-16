from src.schedule_generator import Booking, WeeklyAvailability, create_schedule

def test_assignment_is_scheduled():
    """Check that an assignment is placed into an available study block."""
    assignment = [
        {
            "course": "Python",
            "title": "Final Project",
            "planned_hours": 2
        }
    ]

    availability = WeeklyAvailability([
        Booking("Study Time", "study", 0, "10:00", "12:00")
    ])

    schedule = create_schedule(assignment, availability)

    assert len(schedule) == 1
    assert schedule[0]["title"] == "Final Project"
    assert schedule[0]["hours"] == 2


def test_multiple_assignments_use_separate_blocks():
    """Check that multiple assignments use different study blocks."""
    assignments = [
        {
            "course": "Python",
            "title": "Final Project",
            "planned_hours": 2
        },
        {
            "course": "Machine Learning",
            "title": "Homework 5",
            "planned_hours": 3
        }
    ]

    availability = WeeklyAvailability([
        Booking("Study Time", "study", 0, "10:00", "12:00"),
        Booking("Study Time", "study", 1, "13:00", "16:00")
    ])

    schedule = create_schedule(assignments, availability)

    assert len(schedule) == 2
    assert schedule[0]["day"] != schedule[1]["day"]
    
def test_assignment_scheduled_before_due_date():
    from datetime import date

    availability = WeeklyAvailability([
        Booking("Study", "study", 0, "10:00", "12:00"),
        Booking("Study", "study", 1, "10:00", "12:00"),
        Booking("Study", "study", 2, "10:00", "12:00")
    ])

    assignments = [{
        "course": "Python",
        "title": "Homework",
        "planned_hours": 2,
        "due_date": "2026-12-17",
        "completed": False
    }]

    schedule = create_schedule(
        assignments,
        availability,
        date(2026, 12, 15)
    )

    assert len(schedule) == 1
    assert schedule[0]["date"] < "2026-12-17"
    
def test_overdue_assignment_not_scheduled():
    from datetime import date

    availability = WeeklyAvailability([
        Booking("Study", "study", 1, "10:00", "12:00")
    ])

    assignments = [{
        "course": "Python",
        "title": "Old Homework",
        "planned_hours": 2,
        "due_date": "2026-12-14",
        "completed": False
    }]

    schedule = create_schedule(
        assignments,
        availability,
        date(2026, 12, 15)
    )

    assert len(schedule) == 0