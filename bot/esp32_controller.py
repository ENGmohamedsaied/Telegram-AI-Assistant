import os
import asyncio
import tempfile

import aiohttp
from dotenv import load_dotenv

load_dotenv()

ESP32_IP = os.getenv("ESP32_IP")
ESP32_AUTH_TOKEN = os.getenv("ESP32_AUTH_TOKEN")
FFMPEG_PATH = os.getenv("FFMPEG_PATH", r"C:\ffmpeg\bin\ffmpeg.exe")

VALID_RELAYS = (1, 2, 3)


async def send_relay_command(relay, state):
    if relay not in VALID_RELAYS:
        raise ValueError("Invalid relay number")

    state = state.upper()
    if state not in ("ON", "OFF"):
        raise ValueError("Invalid relay state")

    if not ESP32_IP or not ESP32_AUTH_TOKEN:
        raise RuntimeError("ESP32_IP or ESP32_AUTH_TOKEN is missing in .env")

    url = f"http://{ESP32_IP}/relay"
    headers = {"X-ESP32-TOKEN": ESP32_AUTH_TOKEN}
    payload = {"relay": relay, "state": state}
    timeout = aiohttp.ClientTimeout(total=10)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload, headers=headers) as response:
            result = await response.json()

            if response.status != 200 or not result.get("ok"):
                raise RuntimeError(f"ESP32 error: {result}")

            # Keep compatibility with telegram_bot.py.
            result["success"] = True
            return result


async def turn_off_all_relays():
    results = []

    for relay in VALID_RELAYS:
        result = await send_relay_command(relay, "OFF")
        results.append(result)

    # telegram_bot.py expects a dictionary containing "success".
    return {"success": True, "results": results}


async def _convert_mp3_to_pcm(mp3_path, pcm_path):
    """
    Convert MP3 to raw PCM: signed 16-bit little-endian,
    16 kHz, mono. This format matches the ESP32 I2S setup.
    """
    if not os.path.isfile(FFMPEG_PATH):
        raise FileNotFoundError(
            f"FFmpeg was not found at: {FFMPEG_PATH}. "
            "Set FFMPEG_PATH in .env to the full ffmpeg.exe path."
        )

    process = await asyncio.create_subprocess_exec(
        FFMPEG_PATH,
        "-y",
        "-i", mp3_path,
        "-f", "s16le",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        pcm_path,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )

    _, stderr = await process.communicate()

    if process.returncode != 0:
        error_text = stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"FFmpeg conversion failed: {error_text[-1500:]}")


async def send_audio_to_esp32(mp3_path):
    """
    Convert an Edge TTS MP3 file to PCM and stream it to the
    ESP32 /audio multipart-upload endpoint.
    """
    if not ESP32_IP or not ESP32_AUTH_TOKEN:
        raise RuntimeError("ESP32_IP or ESP32_AUTH_TOKEN is missing in .env")

    pcm_file = tempfile.NamedTemporaryFile(suffix=".pcm", delete=False)
    pcm_path = pcm_file.name
    pcm_file.close()

    try:
        await _convert_mp3_to_pcm(mp3_path, pcm_path)

        url = f"http://{ESP32_IP}/audio"
        headers = {"X-ESP32-TOKEN": ESP32_AUTH_TOKEN}
        timeout = aiohttp.ClientTimeout(total=180, connect=10)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            with open(pcm_path, "rb") as pcm_audio:
                form = aiohttp.FormData()
                form.add_field(
                    "audio",
                    pcm_audio,
                    filename="assistant_reply.pcm",
                    content_type="application/octet-stream",
                )

                async with session.post(
                    url,
                    data=form,
                    headers=headers,
                ) as response:
                    try:
                        result = await response.json(content_type=None)
                    except Exception:
                        response_text = await response.text()
                        raise RuntimeError(
                            f"ESP32 returned HTTP {response.status}: "
                            f"{response_text}"
                        )

                    if response.status != 200 or not result.get("ok"):
                        raise RuntimeError(f"ESP32 audio error: {result}")

                    return result

    finally:
        if os.path.exists(pcm_path):
            try:
                os.remove(pcm_path)
            except OSError:
                pass
