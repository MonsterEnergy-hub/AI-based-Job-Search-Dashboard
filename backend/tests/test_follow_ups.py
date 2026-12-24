from datetime import date, datetime, timezone

from app.services.follow_ups import follow_up_due_date, is_follow_up_due

START = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)


def test_follow_up_is_due_one_calendar_week_after_applying():
    assert follow_up_due_date(START) == date(2026, 12, 28)


def test_follow_up_is_not_due_before_the_week_is_over():
    assert not is_follow_up_due(START, date(2026, 12, 27))
    assert is_follow_up_due(START, date(2026, 12, 28))
