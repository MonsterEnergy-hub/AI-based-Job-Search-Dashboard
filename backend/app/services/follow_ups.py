from datetime import date, datetime, timedelta

FOLLOW_UP_DAYS = 7


def _as_date(value: datetime) -> date:
    return value.date() if value.tzinfo is None else value.astimezone().date()


def follow_up_due_date(anchor: datetime) -> date:
    """Eine Woche nach der Bewerbung; Wochenenden zählen mit."""
    return _as_date(anchor) + timedelta(days=FOLLOW_UP_DAYS)


def is_follow_up_due(anchor: datetime, today: date | None = None) -> bool:
    return (today or datetime.now().astimezone().date()) >= follow_up_due_date(anchor)
