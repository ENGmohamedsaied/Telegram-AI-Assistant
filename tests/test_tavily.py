
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
from bot.web_search import search_web


async def main():
    query = "Latest technology news in 2026"

    print("Searching the internet...\n")

    result = await search_web(query)

    print("=" * 50)
    print(result)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
