
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from bot.ai_engine import ask_ai

async def main():
    print("Testing Groq AI...")
    print("-" * 40)

    question = "عرف نفسك في جملتين باللغة العربية."

    try:
        answer = await ask_ai(question, "test_groq")
        print("\nAI Response:")
        print(answer)
        print("\nGroq test completed.")

    except Exception as error:
        print(f"\nTest failed: {type(error).__name__}: {error}")

if __name__ == "__main__":
    asyncio.run(main())
