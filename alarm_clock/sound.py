from __future__ import annotations

import math
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TextIO
import wave


SAMPLE_RATE = 44_100
TONE_FREQUENCY = 880
TONE_DURATION_SECONDS = 0.35
TONE_VOLUME = 0.35


def play_alarm_sound() -> None:
    if _play_native_windows_beep():
        return

    with tempfile.TemporaryDirectory(prefix="alarm-clock-") as temp_dir:
        tone_path = Path(temp_dir) / "alarm.wav"
        write_tone_file(tone_path)
        if _play_with_system_player(tone_path):
            return

    ring_terminal_bell()


def ring_terminal_bell(output: TextIO = sys.stdout, repeats: int = 3) -> None:
    output.write("\a" * repeats)
    output.flush()


def write_tone_file(path: Path) -> None:
    frame_count = int(SAMPLE_RATE * TONE_DURATION_SECONDS)
    amplitude = int(32767 * TONE_VOLUME)

    with wave.open(str(path), "wb") as tone_file:
        tone_file.setnchannels(1)
        tone_file.setsampwidth(2)
        tone_file.setframerate(SAMPLE_RATE)

        for frame_index in range(frame_count):
            sample_time = frame_index / SAMPLE_RATE
            sample = int(amplitude * math.sin(2 * math.pi * TONE_FREQUENCY * sample_time))
            tone_file.writeframesraw(struct.pack("<h", sample))


def _play_native_windows_beep() -> bool:
    if sys.platform != "win32":
        return False

    try:
        import winsound

        winsound.Beep(TONE_FREQUENCY, int(TONE_DURATION_SECONDS * 1000))
        return True
    except RuntimeError:
        return False


def _play_with_system_player(tone_path: Path) -> bool:
    for command in _player_commands(tone_path):
        try:
            completed = subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue

        if completed.returncode == 0:
            return True

    return False


def _player_commands(tone_path: Path) -> list[list[str]]:
    player_options = [
        ("paplay", ["paplay", str(tone_path)]),
        ("aplay", ["aplay", "-q", str(tone_path)]),
        ("afplay", ["afplay", str(tone_path)]),
    ]
    return [command for executable, command in player_options if shutil.which(executable)]
