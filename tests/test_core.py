from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
import tempfile
import unittest
import wave

from alarm_clock.core import (
    AlarmBook,
    AlarmError,
    format_duration,
    parse_add_arguments,
    parse_clock_time,
    parse_relative_duration,
)
from alarm_clock.sound import SAMPLE_RATE, ring_terminal_bell, write_tone_file


class DurationParsingTests(unittest.TestCase):
    def test_parses_seconds_minutes_and_hours(self) -> None:
        self.assertEqual(parse_relative_duration("10s"), timedelta(seconds=10))
        self.assertEqual(parse_relative_duration("5m"), timedelta(minutes=5))
        self.assertEqual(parse_relative_duration("2h"), timedelta(hours=2))

    def test_rejects_invalid_duration(self) -> None:
        with self.assertRaises(AlarmError):
            parse_relative_duration("10 minutes")


class ClockTimeParsingTests(unittest.TestCase):
    def test_schedules_time_later_today(self) -> None:
        now = datetime(2026, 6, 23, 9, 15)
        self.assertEqual(parse_clock_time("10:30", now), datetime(2026, 6, 23, 10, 30))

    def test_schedules_elapsed_time_for_tomorrow(self) -> None:
        now = datetime(2026, 6, 23, 9, 15)
        self.assertEqual(parse_clock_time("08:30", now), datetime(2026, 6, 24, 8, 30))

    def test_rejects_out_of_range_time(self) -> None:
        with self.assertRaises(AlarmError):
            parse_clock_time("25:00", datetime(2026, 6, 23, 9, 15))


class AddCommandParsingTests(unittest.TestCase):
    def test_parses_relative_add_command(self) -> None:
        now = datetime(2026, 6, 23, 9, 15, 10)
        when, message = parse_add_arguments(["in", "10s", "stand", "up"], now)
        self.assertEqual(when, datetime(2026, 6, 23, 9, 15, 20))
        self.assertEqual(message, "stand up")

    def test_uses_default_message(self) -> None:
        now = datetime(2026, 6, 23, 9, 15)
        _, message = parse_add_arguments(["10:00"], now)
        self.assertEqual(message, "Alarm")


class AlarmBookTests(unittest.TestCase):
    def test_adds_lists_and_cancels_alarm(self) -> None:
        book = AlarmBook()
        alarm = book.add(datetime.now() + timedelta(minutes=5), "tea")

        self.assertEqual(book.upcoming(), [alarm])
        self.assertEqual(book.cancel(alarm.id), alarm)
        self.assertEqual(book.upcoming(), [])

    def test_pops_due_alarms(self) -> None:
        book = AlarmBook()
        now = datetime.now().replace(microsecond=0)
        due_alarm = book.add(now + timedelta(seconds=1), "due")
        future_alarm = book.add(now + timedelta(minutes=5), "future")

        self.assertEqual(book.pop_due(now + timedelta(seconds=2)), [due_alarm])
        self.assertEqual(book.upcoming(), [future_alarm])


class FormattingTests(unittest.TestCase):
    def test_formats_duration_compactly(self) -> None:
        self.assertEqual(format_duration(45), "45s")
        self.assertEqual(format_duration(125), "2m 5s")
        self.assertEqual(format_duration(3660), "1h 1m")


class SoundTests(unittest.TestCase):
    def test_terminal_bell_repeats(self) -> None:
        output = StringIO()

        ring_terminal_bell(output=output, repeats=2)

        self.assertEqual(output.getvalue(), "\a\a")

    def test_writes_valid_tone_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            tone_path = Path(temp_dir) / "alarm.wav"

            write_tone_file(tone_path)

            with wave.open(str(tone_path), "rb") as tone_file:
                self.assertEqual(tone_file.getnchannels(), 1)
                self.assertEqual(tone_file.getsampwidth(), 2)
                self.assertEqual(tone_file.getframerate(), SAMPLE_RATE)
                self.assertGreater(tone_file.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()
