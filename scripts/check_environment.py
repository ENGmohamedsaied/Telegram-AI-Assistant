
"""
check_environment.py
Checks the project environment without displaying secret values.
"""

import importlib.metadata as metadata
import platform
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent

# The script lives in scripts/; the project root is one level up.
if BASE_DIR.name == "scripts":
    BASE_DIR = BASE_DIR.parent

REQUIRED_PACKAGES = [
    "python-telegram-bot",
    "groq",
    "tavily-python",
    "python-dotenv",
    "requests",
]

REQUIRED_FOLDERS = [
    Path("bot"),
    Path("esp32"),
    Path("tests"),
    Path("scripts"),
]

REQUIRED_FILES = [
    Path("requirements.txt"),
    Path(".env.example"),
    Path(".gitignore"),
    Path(".env"),
    Path("telegram_bot.py"),
    Path("bot") / "__init__.py",
]

REQUIRED_ENV_KEYS = [
    "TELEGRAM_BOT_TOKEN",
    "GROQ_API_KEY",
    "TAVILY_API_KEY",
    "ALLOWED_TELEGRAM_USER_ID",
    "ESP32_IP",
]

failures = []


def report(ok, message):
    if ok:
        print(f"[OK]   {message}")
    else:
        print(f"[FAIL] {message}")
        failures.append(message)


def check_system():
    print("\n=== 1) System and Python ===")
    print(f"OS: {platform.system()} {platform.release()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Python path: {sys.executable}")

    report(platform.system() == "Windows", "Windows operating system")

    report(
        sys.version_info >= (3, 10),
        "Python 3.10 or newer"
    )

    in_venv = sys.prefix != sys.base_prefix

    report(in_venv, "Virtual environment is active")

    expected_venv = (BASE_DIR / "venv").resolve()

    report(
        in_venv and Path(sys.prefix).resolve() == expected_venv,
        "Using this project's virtual environment"
    )


def check_folders_and_files():
    print("\n=== 2) Project folders and files ===")

    for folder in REQUIRED_FOLDERS:
        report(
            (BASE_DIR / folder).is_dir(),
            f"Folder: {folder}"
        )

    for file in REQUIRED_FILES:
        report(
            (BASE_DIR / file).is_file(),
            f"File: {file}"
        )


def check_packages():
    print("\n=== 3) Python packages ===")

    for package in REQUIRED_PACKAGES:
        try:
            version = metadata.version(package)
            report(True, f"{package}: {version}")
        except metadata.PackageNotFoundError:
            report(False, f"{package} is not installed")


def check_env_file():
    print("\n=== 4) Environment configuration ===")

    env_path = BASE_DIR / ".env"

    if not env_path.is_file():
        report(False, ".env file exists")
        return

    found_keys = set()

    with open(env_path, "r", encoding="utf-8-sig") as file:
        for line in file:
            line = line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key = line.split("=", 1)[0].strip()
            found_keys.add(key)

    for key in REQUIRED_ENV_KEYS:
        report(key in found_keys, f".env key exists: {key}")

    print("Secret values are not displayed.")
    print("Empty values are expected at this stage.")


def main():
    print("=" * 55)
    print(" TELEGRAM AI ASSISTANT - ENVIRONMENT CHECK")
    print("=" * 55)

    check_system()
    check_folders_and_files()
    check_packages()
    check_env_file()

    print("\n" + "=" * 55)

    if failures:
        print(f"RESULT: {len(failures)} problem(s) found.")
        print("Review the [FAIL] lines above.")
    else:
        print("RESULT: All checks passed.")

    print("=" * 55)

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
