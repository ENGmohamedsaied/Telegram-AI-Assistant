
import os
import asyncio
from dotenv import load_dotenv
from telegram import Bot

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def main():
    if not TOKEN:
        print("[FAIL] Telegram token is missing!")
        return

    bot = Bot(token=TOKEN)

    try:
        await bot.initialize()

        me = await bot.get_me()

        print("=" * 45)
        print("[OK] Telegram connection successful!")
        print(f"Bot name: {me.first_name}")
        print(f"Bot username: @{me.username}")
        print(f"Bot ID: {me.id}")
        print("=" * 45)

    except Exception as error:
        print("[FAIL] Telegram connection failed!")
        print(f"Error: {type(error).__name__}: {error}")

    finally:
        await bot.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
