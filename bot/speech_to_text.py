
from groq import AsyncGroq
from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

client = AsyncGroq(api_key=API_KEY)


async def transcribe_audio(audio_bytes: bytes) -> str:
    """
    Convert Telegram voice message into text using Groq Whisper.
    Supports automatic language detection.
    """

    try:
        transcription = await client.audio.transcriptions.create(
            file=("voice.ogg", audio_bytes),
            model="whisper-large-v3-turbo",
            response_format="text",
        )

        if not transcription:
            return ""

        return str(transcription).strip()

    except Exception as error:
        print(
            f"Whisper Error: {type(error).__name__}: {error}"
        )
        return ""
