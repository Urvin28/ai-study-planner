from datetime import date, timedelta
import matplotlib.pyplot as plt

class Booking:
    """Block out time in the students schedule.
    """
    def __init__(self, title, block_type, day, start, end):
        """Create schedule booking & check valid values.
        """
        if len(title) == 0:
            raise ValueError("Booking title cannot be empty.")
        if block_type != "study" and block_type != "busy":
            raise ValueError("Booking type must be study or busy.")
        if day < 0 or day > 6:
            raise ValueError("Day must be a value from 0 to 6.")
        if len(start) != 5 or len(end) != 5:
            raise ValueError("Times need to use HH:MM format.")
        if start >= end:
            raise ValueError("End time must be after start time.")
        
        self.title = title
        self.type = block_type
        self.day = day
        self.start = start
        self.end = end
        
    def to_dict(self):
        """Return booking info as a dictionary.
        """
        return {
            "title": self.title,
            "type": self.type,
            "day": self.day,
            "start": self.start,
            "end": self.end
        }
    
    def __str__(self):
        """Display booking info.
        """
        return self.title + ": " + self.type + ", " + self.start + "-" + self.end

class WeeklyAvailability:
    """Store student's weekly bookings.
    """
    
    def __init__(self, blocks=None):
        """Create weekly availability schedule.
        """
        
        self.blocks = []
        if blocks:
            for block in blocks:
                if isinstance(block, Booking):
                    self.blocks.append(block)
                elif isinstance(block, dict):
                    new_booking = Booking(
                        block["title"],
                        block["type"],
                        block["day"],
                        block["start"],
                        block["end"]
                    )
                    self.blocks.append(new_booking)
                else:
                    raise TypeError("Invalid booking information.")
                
    def add_booking(self, booking):
        """Add a booking to the schedule.
        """
        if isinstance(booking, Booking):
            self.blocks.append(booking)
        else:
            raise TypeError("Booking must be a Booking object.")
    
    def get_study_blocks(self, day):
        """Return study blocks for day.
        """
        return [
            block for block in self.blocks
            if block.day == day and block.type == "study"
        ]

    def get_busy_blocks(self, day):
        """Return busy periods for a specific day."""
        return [
            block for block in self.blocks
            if block.day == day and block.type == "busy"
        ]

    def __str__(self):
        """Display the number of weekly bookings."""
        return "Weekly availability with " + str(len(self.blocks)) + " bookings."
    
    def __len__(self):
        """Return number of bookings.
        """
        return len(self.blocks)
    
def create_schedule(assignments, availability, planning_date=None):
    """Create a weekly schedule using prioritized assignments.
    """
    enforce_dates = planning_date is not None
    if planning_date is None:
        planning_date = date.today()

    schedule = []
    used_blocks = []
    week_start = planning_date - timedelta(days=planning_date.weekday())

    def get_due_date(assignment):
        return assignment.get("due_date", "9999-12-31")

    assignments = sorted(assignments, key=get_due_date)

    for assignment in assignments:
            # Skip completed assignments
            if assignment.get("completed", False):
                continue

            # Read assignment due date
            if assignment.get("due_date"):
                due_date = date.fromisoformat(assignment["due_date"])
            else:
                due_date = None

            # Skip overdue assignments
            if due_date is not None and due_date <= planning_date:
                continue

            hours_needed = float(assignment["planned_hours"])

            for day in range(7):
                # Convert weekday to actual calendar date
                block_date = week_start + timedelta(days=day)

                # Skip days before today
                if enforce_dates and block_date < planning_date:
                    continue

                # Skip days on or after the due date
                if due_date is not None and block_date >= due_date:
                    continue
                study_blocks = availability.get_study_blocks(day)

                for block in study_blocks:
                    # Do not reuse a study block
                    if block in used_blocks:
                        continue
                    start_minutes = (
                        int(block.start[:2]) * 60 +
                        int(block.start[3:])
                    )
                    end_minutes = (
                        int(block.end[:2]) * 60 +
                        int(block.end[3:])
                    )
                    available_hours = (end_minutes - start_minutes) / 60
                    
                    if hours_needed <= 0:
                        break
                    hours_to_schedule = min(hours_needed, available_hours)
                    scheduled_end = start_minutes + int(hours_to_schedule * 60)
                    schedule.append({
                        "course": assignment["course"],
                        "title": assignment["title"],
                        "day": day,
                        "date": block_date.isoformat(),
                        "start": block.start,
                        "end": f"{scheduled_end // 60:02d}:{scheduled_end % 60:02d}",
                        "hours": hours_to_schedule
                    })
                    hours_needed -= hours_to_schedule
                    used_blocks.append(block)
                if hours_needed <= 0:
                    break
    return schedule


def plot_schedule(schedule):
    """Display weekly study schedule.
    """
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    
    for day in range(7):
        for item in schedule:
            if item["day"] == day:
                print(days[day], "-", item["title"], item["start"], "to", item["end"])
    
    plt.figure(figsize=(10, 5))
    
    for item in schedule:
        plt.bar(
            item["day"],
            item["hours"],
            bottom=int(item["start"][:2]),
            label=item["title"]
        )
        plt.text(
            item["day"],
            int(item["start"][:2]) + item["hours"] / 2,
            item["title"],
            ha="center",
            va="center",
            fontsize=8
)
    plt.xticks(range(7), days)
    plt.ylabel("Hour")
    plt.yticks(range(8, 22))
    plt.ylim(8, 21)
    plt.title("Weekly Study Schedule")
    plt.legend()
    plt.show()