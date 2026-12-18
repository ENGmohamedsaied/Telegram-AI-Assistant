
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from bot.esp32_controller import send_relay_command, turn_off_all_relays


async def main():
    print("Testing ESP32 connection...")

    try:
        result = await send_relay_command(1, "ON")
        print("LED 1 ON:", result)

        input("Press Enter to turn LED 1 OFF...")

        result = await send_relay_command(1, "OFF")
        print("LED 1 OFF:", result)

        input("Press Enter to turn all LEDs OFF...")

        result = await turn_off_all_relays()
        print("All LEDs OFF:", result)

        print("ESP32 test completed successfully!")

    except Exception as e:
        print("ERROR:", e)


if __name__ == "__main__":
    asyncio.run(main())
