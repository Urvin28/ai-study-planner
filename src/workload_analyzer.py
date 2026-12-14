from datetime import date 
from src.models import Assignment
from math import isfinite
import re

def validate_estimate(hours):
    """Check a workload estimate received from the Assignment model."""
    if hours is None:
        return

    # Add a check here that raises ValueError for a non-finite number.
    if not isfinite(hours):
        raise ValueError("Estimated hours must be a finite number.")



def estimate_workload(assignment: Assignment, default_hours: float) -> float:
    """ Returns the hours to plan for one assignment """
    hours = assignment.estimated_hours

    if hours is None:
        hours = default_hours


    validate_estimate(hours)
    if hours < 0:
        raise ValueError("Estimated hours must be non-negative.")

    return hours
        
def build_workload_report(
    assignments: list[Assignment],
    default_hours: float,
    title_hours: dict[str, float] | None = None,
) -> list[dict]:
    """Return planned hours and the estimate source for unfinished assignments."""
    title_hours = title_hours or {}
    report = []

    for assignment in assignments:
        if assignment.completed:
            continue

        fallback_hours = default_hours
        source = "default"

        if assignment.estimated_hours is not None:
            source = "existing estimate"
        else:
            description = getattr(assignment, "description", None) or ""
            fields = (
                ("keyword match", assignment.title),
                ("description match", description),
            )

            for label, text in fields:
                for keyword, hours in title_hours.items():
                    pattern = rf"\b{re.escape(keyword.casefold())}\b"
                    if re.search(pattern, text.casefold()):
                        fallback_hours = hours
                        source = f"{label}: {keyword}"
                        break

                if source != "default":
                    break

        row = assignment.to_dict()
        row["planned_hours"] = estimate_workload(assignment, fallback_hours)
        row["estimate_source"] = source
        row["used_default_estimate"] = source == "default"
        report.append(row)

    return report


def prioritize_workload(report: list[dict], planning_date: date) -> list[dict]:
    """Sort upcoming assignments by deadline and put overdue work last."""
    prioritized = []

    for row in report:
        due_date = date.fromisoformat(row["due_date"])
        days_until_due = (due_date - planning_date).days

        prioritized.append({
            **row,
            "days_until_due": days_until_due,
            "is_overdue": days_until_due < 0,
        })

    return sorted(
        prioritized,
        key=lambda row: (row["is_overdue"], row["due_date"]),
    )


class WorkloadAnalyzer:
    """Prepare prioritized assignment for the weekly schedule."""

    def __init__(
            self, 
            assignments: list[Assignment],
            default_hours: float = 2.0,
            title_hours: dict[str, float] | None = None
    ):
        """Store the assignments and settings used to estimate study time"""
        self.assignments = assignments
        self.default_hours = default_hours
        self.title_hours = title_hours

    def prepare(self, planning_date: date) -> list[dict]:
        """Return a prioritized workload report for the given date."""
        report = build_workload_report(
            self.assignments,
            self.default_hours,
            self.title_hours,
        )
        return prioritize_workload(report, planning_date)

    