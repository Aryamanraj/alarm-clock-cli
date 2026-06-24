from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv


ROOT = Path(__file__).resolve().parents[1]
BUILD_VENV = ROOT / ".venv-build"


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-platform developer tasks.")
    parser.add_argument(
        "command",
        choices=["run", "api", "test", "build", "clean", "precommit", "help"],
        nargs="?",
        default="help",
    )
    args = parser.parse_args()

    commands = {
        "run": run_app,
        "api": run_api,
        "test": run_tests,
        "build": build_package,
        "clean": clean,
        "precommit": precommit,
        "help": show_help,
    }
    return commands[args.command]()


def show_help() -> int:
    print("Alarm Clock CLI developer tasks")
    print()
    print("Usage:")
    print("  python scripts/dev.py run")
    print("  python scripts/dev.py api")
    print("  alarm-clock-api")
    print("  python scripts/dev.py test")
    print("  python scripts/dev.py build")
    print("  python scripts/dev.py clean")
    print("  python scripts/dev.py precommit")
    return 0


def run_app() -> int:
    return run([sys.executable, "-m", "alarm_clock"])


def run_api() -> int:
    return run([sys.executable, "-m", "uvicorn", "alarm_clock.api:app", "--reload"])


def run_tests() -> int:
    return run([sys.executable, "-m", "unittest", "discover", "-s", "tests"])


def precommit() -> int:
    checks = [
        [sys.executable, "-m", "unittest"],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        [sys.executable, "-m", "compileall", "-q", "alarm_clock", "tests", "scripts"],
    ]

    for check in checks:
        exit_code = run(check)
        if exit_code != 0:
            return exit_code
    return 0


def build_package() -> int:
    create_build_venv()
    build_python = venv_python(BUILD_VENV)

    install_exit_code = run([str(build_python), "-m", "pip", "install", "--upgrade", "pip", "build"])
    if install_exit_code != 0:
        return install_exit_code

    return run([str(build_python), "-m", "build"])


def clean() -> int:
    for path in [ROOT / "build", ROOT / "dist", BUILD_VENV]:
        remove_path(path)

    for path in ROOT.glob("*.egg-info"):
        remove_path(path)

    for path in ROOT.rglob("__pycache__"):
        remove_path(path)

    for pattern in ("*.pyc", "*.pyo"):
        for path in ROOT.rglob(pattern):
            remove_path(path)

    return 0


def create_build_venv() -> None:
    if venv_python(BUILD_VENV).exists():
        return
    venv.EnvBuilder(with_pip=True).create(BUILD_VENV)


def venv_python(venv_path: Path) -> Path:
    if os.name == "nt":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def run(command: list[str]) -> int:
    completed = subprocess.run(command, cwd=ROOT, check=False)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
