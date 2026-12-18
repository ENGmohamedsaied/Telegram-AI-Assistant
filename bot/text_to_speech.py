
import re
import edge_tts

# Arabic voice
ARABIC_VOICE = "ar-EG-SalmaNeural"

# English voice
ENGLISH_VOICE = "en-US-GuyNeural"


def clean_text_for_tts(text: str) -> str:
    """Clean Markdown formatting before converting text to speech."""

    if not text:
        return ""

    # Remove code blocks but preserve their content
    text = re.sub(r"```(?:.*?)\n(.*?)```", r"\1", text, flags=re.DOTALL)

    # Remove inline code formatting
    text = re.sub(r"`([^`]*)`", r"\1", text)

    # Keep link text and remove the URL
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # Remove Markdown headings
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)

    # Remove Markdown bold and italic markers
    text = re.sub(r"\*\*|__|~~", "", text)
    text = re.sub(r"(?<!\w)\*(?!\s)", "", text)
    text = re.sub(r"(?<!\w)_(?!\w)", "", text)

    # Remove list markers
    text = re.sub(r"(?m)^\s*[-+*]\s+", "", text)
    text = re.sub(r"(?m)^\s*\d+[.)]\s+", "", text)

    # Remove Markdown quote markers
    text = re.sub(r"(?m)^\s*>\s?", "", text)

    # Convert line breaks into natural speech pauses
    text = re.sub(r"\n+", ". ", text)

    # Remove repeated spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Clean repeated punctuation
    text = re.sub(r"([،,.!?؟])\1+", r"\1", text)

    return text.strip()


def detect_voice(text: str) -> str:
    """Detect Arabic or English and select the suitable voice."""

    if re.search(r"[\u0600-\u06FF]", text):
        return ARABIC_VOICE

    return ENGLISH_VOICE


async def generate_speech(text: str, output_path: str) -> str:
    """Convert cleaned text into an MP3 audio file."""

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    # Clean text only for audio generation
    speech_text = clean_text_for_tts(text)

    if not speech_text:
        raise ValueError("No readable text available for speech.")

    voice = detect_voice(speech_text)

    communicate = edge_tts.Communicate(
        text=speech_text,
        voice=voice
    )

    await communicate.save(output_path)

    return output_path
