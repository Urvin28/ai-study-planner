from datetime import date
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
    
def create_schedule(assignments, availability):
    """Create a weekly schedule using prioritized assignments.
    """
    schedule = []
    used_blocks = []
    
    for assignment in assignments:
        hours_needed = assignment["planned_hours"]
        
        for day in range(7):
            study_blocks = availability.get_study_blocks(day)
        
            for block in availability.get_study_blocks(day):
                if block not in used_blocks:
                    start_hour = int(block.start[:2])
                    end_hour = int(block.end[:2])
                    available_hours = end_hour - start_hour
                    
                    if hours_needed > 0:
                        hours_to_schedule = min(hours_needed, available_hours)
                        schedule.append({
                            "course": assignment["course"],
                            "title": assignment["title"],
                            "day": day,
                            "start": block.start,
                            "end": block.end,
                            "hours": hours_to_schedule
                        })
                        hours_needed = hours_needed - hours_to_schedule
                        used_blocks.append(block)
                        break
                    
                if hours_needed <= 0:
                    break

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