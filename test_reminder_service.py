from datetime import datetime, timezone

from reminder_service import BuyerUpdate, reminder_due


def test_expired_deadline_is_not_scheduled():
    now = datetime(2026, 1, 2, tzinfo=timezone.utc)
    update = BuyerUpdate("order-17", datetime(2026, 1, 1, tzinfo=timezone.utc), "late")
    assert reminder_due(update, now) is False
