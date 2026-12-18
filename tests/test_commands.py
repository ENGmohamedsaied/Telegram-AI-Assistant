
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.command_processor import detect_relay_command
from bot.esp32_controller import VALID_RELAYS


test_messages = [
    "شغل الريليه الأول",
    "اقفل الريليه التاني",
    "افتح الريليه التالت",
    "اطفي كل الريليهات",
    "Turn on relay 1",
    "Turn off relay 2",
    "Hello, how are you?",
]

for message in test_messages:
    command = detect_relay_command(message)

    print("-" * 45)
    print("Input:", message)

    if command is None:
        print("AI Message: Send to Groq")
        continue

    if command["type"] == "relay":
        relay = command["relay"]

        if relay in VALID_RELAYS:
            print(
                f"Validated: Relay {relay} "
                f"{command['state']}"
            )
        else:
            print("Rejected: Invalid relay")

    elif command["type"] == "all_relays":
        print("Validated: All relays OFF")

