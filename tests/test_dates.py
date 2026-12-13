from datetime import date

from app.models.recurring_payment import PaymentFrequency
from app.utils.dates import next_due_date


def test_weekly() -> None:
    assert next_due_date(date(2026, 12, 1), PaymentFrequency.WEEKLY) == date(2026, 12, 8)


def test_monthly_clamps_day() -> None:
    assert next_due_date(date(2027, 1, 31), PaymentFrequency.MONTHLY) == date(2027, 2, 28)


def test_monthly_year_rollover() -> None:
    assert next_due_date(date(2026, 12, 15), PaymentFrequency.MONTHLY) == date(2027, 1, 15)


def test_yearly_leap_day() -> None:
    assert next_due_date(date(2028, 2, 29), PaymentFrequency.YEARLY) == date(2029, 2, 28)
