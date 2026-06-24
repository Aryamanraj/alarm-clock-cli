from datetime import datetime, timedelta
import unittest

from alarm_clock.service import AlarmNotFoundError, AlarmService


class AlarmServiceTests(unittest.TestCase):
    def test_creates_clock_alarm(self) -> None:
        service = AlarmService()
        now = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)

        alarm = service.create_clock_alarm("09:30", "stand up", now=now)

        self.assertEqual(alarm.when, now.replace(hour=9, minute=30))
        self.assertEqual(alarm.message, "stand up")
        self.assertEqual(alarm.status, "scheduled")
        self.assertEqual(service.list_alarms(), [alarm])

    def test_creates_relative_alarm(self) -> None:
        service = AlarmService()
        now = datetime.now().replace(hour=9, minute=0, second=5, microsecond=0) + timedelta(days=1)

        alarm = service.create_relative_alarm("10s", "stretch", now=now)

        self.assertEqual(alarm.when, now.replace(second=15))
        self.assertEqual(alarm.message, "stretch")

    def test_get_missing_alarm_raises_not_found(self) -> None:
        service = AlarmService()

        with self.assertRaises(AlarmNotFoundError):
            service.get_alarm(99)

    def test_cancel_returns_cancelled_alarm(self) -> None:
        service = AlarmService()
        alarm = service.create_alarm(datetime.now() + timedelta(minutes=5), "tea")

        cancelled_alarm = service.cancel_alarm(alarm.id)

        self.assertEqual(cancelled_alarm.id, alarm.id)
        self.assertEqual(cancelled_alarm.status, "cancelled")
        self.assertEqual(service.list_alarms(), [])

    def test_pop_due_alarms_returns_ringing_alarms(self) -> None:
        service = AlarmService()
        now = datetime.now().replace(microsecond=0)
        alarm = service.create_alarm(now + timedelta(seconds=1), "due")

        due_alarms = service.pop_due_alarms(now + timedelta(seconds=2))

        self.assertEqual(len(due_alarms), 1)
        self.assertEqual(due_alarms[0].id, alarm.id)
        self.assertEqual(due_alarms[0].status, "ringing")


if __name__ == "__main__":
    unittest.main()
