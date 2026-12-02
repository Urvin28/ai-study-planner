"""Analyze assignment workload and calculate deadline-aware priorities.

Expected assignment fields:
    course: str
    title: str
    due_date: date or ISO-format date string
    estimated_hours: number or None

The analyzer will preserve the assignment fields and add workload, urgency,
and priority values for the weekly scheduler.
"""


from math import isfinite


def validate_estimate(hours):
    """Check a workload estimate received from the Assignment model."""
    if hours is None:
        return

    # Add a check here that raises ValueError for a non-finite number.
    if not isfinite(hours):
        raise ValueError("Estimated hours must be a finite number.")

    