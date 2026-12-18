
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from bot.ai_engine import ask_ai


async def main():

    conversation_id = "test_user_001"

    # Test 1: General knowledge
    print("\n===== TEST 1: GENERAL QUESTION =====")

    answer = await ask_ai(
        "اشرحلي باختصار يعني ايه ESP32",
        conversation_id
    )

    print(answer)

    # Test 2: Internet search
    print("\n===== TEST 2: WEB SEARCH =====")

    answer = await ask_ai(
        "ما أحدث أخبار الذكاء الاصطناعي في ديسمبر 2026؟",
        conversation_id
    )

    print(answer)

    # Test 3: Conversation memory
    print("\n===== TEST 3: MEMORY =====")

    answer = await ask_ai(
        "أنا سألتك من شوية عن إيه؟",
        conversation_id
    )

    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
