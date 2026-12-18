
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from bot.text_to_speech import generate_speech


async def main():
    print("Generating Arabic audio...")

    await generate_speech(
        "أهلاً بيك، أنا المساعد الذكي بتاعك. أقدر أساعدك في أي وقت.",
        "test_arabic.mp3"
    )

    print("Arabic audio generated successfully!")

    print("Generating English audio...")

    await generate_speech(
        "Hello! I am your smart assistant. How can I help you today?",
        "test_english.mp3"
    )

    print("English audio generated successfully!")


if __name__ == "__main__":
    asyncio.run(main())
