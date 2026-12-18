
import os
import asyncio

from dotenv import load_dotenv
from tavily import TavilyClient

# Load environment variables
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing in .env")

# Initialize Tavily
tavily_client = TavilyClient(api_key=TAVILY_API_KEY)


def search_web_sync(query: str) -> str:
    """
    Search the internet using Tavily.
    Returns a readable summary of search results.
    """

    try:
        response = tavily_client.search(
            query=query,
            search_depth="basic",
            max_results=5,
            include_answer=True,
        )

        output = []

        # Tavily direct answer
        answer = response.get("answer")

        if answer:
            output.append("SEARCH ANSWER:\n" + answer)

        # Search results
        results = response.get("results", [])

        for index, result in enumerate(results, start=1):
            title = result.get("title", "No title")
            content = result.get("content", "")
            url = result.get("url", "")

            output.append(
                f"\nResult {index}:\n"
                f"Title: {title}\n"
                f"Content: {content}\n"
                f"URL: {url}"
            )

        if not output:
            return "No useful search results were found."

        return "\n".join(output)

    except Exception as error:
        print(f"Tavily Error: {type(error).__name__}: {error}")
        return "Web search is currently unavailable."


async def search_web(query: str) -> str:
    """
    Async wrapper to avoid blocking the Telegram bot.
    """
    return await asyncio.to_thread(search_web_sync, query)
