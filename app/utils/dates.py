import calendar
from datetime import date, timedelta

from app.models.recurring_payment import PaymentFrequency


def add_months(value: date, months: int) -> date:
    """Add months to a date, clamping the day to the month length."""
    index = value.month - 1 + months
    year = value.year + index // 12
    month = index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def next_due_date(current: date, frequency: PaymentFrequency) -> date:
    """Return the next due date for a payment frequency."""
    if frequency == PaymentFrequency.WEEKLY:
        return current + timedelta(days=7)
    if frequency == PaymentFrequency.MONTHLY:
        return add_months(current, 1)
    return add_months(current, 12)
