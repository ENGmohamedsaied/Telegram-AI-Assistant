
import os
import logging
import tempfile

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from bot.ai_engine import ask_ai
from bot.speech_to_text import transcribe_audio
from bot.text_to_speech import generate_speech

# Relay and speaker control
from bot.command_processor import detect_relay_command
from bot.esp32_controller import (
    send_relay_command,
    send_audio_to_esp32,
)

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = os.getenv("ALLOWED_TELEGRAM_USER_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def is_authorized(update: Update) -> bool:
    user = update.effective_user

    return (
        user is not None
        and str(user.id) == ALLOWED_USER_ID
    )


async def handle_relay_command(message, command):
    """Execute an individual or all-relays command."""

    try:
        command_type = command.get("type")
        state = command.get("state")

        # Control one relay
        if command_type == "relay":
            relay = command.get("relay")

            if relay not in (1, 2, 3) or state not in ("ON", "OFF"):
                await message.reply_text(
                    "⚠️ أمر التحكم غير صحيح."
                )
                return True

            result = await send_relay_command(relay, state)

            if result.get("success"):
                action = "تشغيل" if state == "ON" else "إيقاف"

                await message.reply_text(
                    f"✅ تم {action} الريليه رقم {relay} بنجاح."
                )
            else:
                await message.reply_text(
                    f"⚠️ لم أتمكن من تنفيذ الأمر على الريليه رقم {relay}."
                )

            logger.info(
                "Relay command processed: Relay %s - %s",
                relay,
                state,
            )
            return True

        # Control all three relays
        if command_type == "all_relays":
            if state not in ("ON", "OFF"):
                await message.reply_text(
                    "⚠️ حالة الأمر غير صحيحة."
                )
                return True

            results = []

            for relay in (1, 2, 3):
                result = await send_relay_command(relay, state)
                results.append(result.get("success", False))

            if all(results):
                action = "تشغيل" if state == "ON" else "إيقاف"

                await message.reply_text(
                    f"✅ تم {action} جميع الريليهات بنجاح."
                )
            else:
                await message.reply_text(
                    "⚠️ تم تنفيذ الأمر جزئيًا أو حدث خطأ. "
                    "تحقق من اتصال ESP32."
                )

            logger.info(
                "All relays command processed: %s",
                state,
            )
            return True

        return False

    except Exception as error:
        logger.error(
            "Relay command error: %s: %s",
            type(error).__name__,
            error,
        )

        await message.reply_text(
            "⚠️ حصلت مشكلة أثناء التحكم في الريليهات. "
            "تأكد من اتصال ESP32."
        )
        return True


async def send_answer_with_audio(message, answer: str):
    """
    Send AI answer as text, play it on ESP32 speaker,
    and also send the MP3 audio to Telegram.
    """

    await message.reply_text(
        answer,
        read_timeout=60,
        write_timeout=60,
    )

    logger.info("Text response sent successfully.")

    audio_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".mp3",
            delete=False,
        ) as audio_file:
            audio_path = audio_file.name

        # Generate speech
        await generate_speech(answer, audio_path)

        # Play audio on external ESP32 speaker
        try:
            speaker_result = await send_audio_to_esp32(audio_path)

            logger.info(
                "ESP32 speaker playback completed: %s PCM bytes",
                speaker_result.get("bytes", "unknown"),
            )

        except Exception as speaker_error:
            logger.error(
                "ESP32 speaker playback failed: %s: %s",
                type(speaker_error).__name__,
                speaker_error,
            )

        # Send audio to Telegram
        with open(audio_path, "rb") as audio:
            await message.reply_audio(
                audio=audio,
                title="Smart Assistant",
                read_timeout=120,
                write_timeout=120,
            )

        logger.info("Telegram audio response sent successfully.")

    except Exception as error:
        logger.error(
            "TTS error: %s: %s",
            type(error).__name__,
            error,
        )

        await message.reply_text(
            "⚠️ تعذر إنشاء الرد الصوتي، "
            "لكن الإجابة المكتوبة وصلت بنجاح."
        )

    finally:
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except OSError:
                logger.warning(
                    "Could not delete temporary audio file."
                )


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_authorized(update):
        await update.message.reply_text(
            "Sorry, you are not authorized."
        )
        return

    await update.message.reply_text(
        "Hello! 👋\n\n"
        "Your Smart Assistant is online!\n\n"
        "AI: Groq\n"
        "Web Search: Tavily\n"
        "Temporary Memory: Enabled\n"
        "Voice Input: Enabled 🎤\n"
        "Voice Output: Enabled 🔊\n"
        "External Speaker: Enabled 🔊\n"
        "Relay Control: Enabled ⚡\n\n"
        "You can send text or voice messages.\n\n"
        "Relay commands:\n"
        "• شغل الريليه الأول\n"
        "• اقفل الريليه التاني\n"
        "• Turn on relay 3\n"
        "• Turn on all relays\n"
        "• Turn off all relays"
    )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_authorized(update):
        return

    message = update.message

    if not message or not message.text:
        return

    conversation_id = str(update.effective_user.id)

    try:
        await context.bot.send_chat_action(
            chat_id=message.chat_id,
            action="typing",
        )

        logger.info("Received a text message.")

        command = detect_relay_command(message.text)

        if command:
            await handle_relay_command(message, command)
            return

        answer = await ask_ai(
            message.text,
            conversation_id,
        )

        await send_answer_with_audio(message, answer)

    except Exception as error:
        logger.error(
            "Text handling error: %s: %s",
            type(error).__name__,
            error,
        )

        await message.reply_text(
            "حصلت مشكلة أثناء معالجة رسالتك. حاول مرة تانية."
        )


async def handle_voice(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_authorized(update):
        return

    message = update.message

    if not message or not message.voice:
        return

    conversation_id = str(update.effective_user.id)

    try:
        await context.bot.send_chat_action(
            chat_id=message.chat_id,
            action="typing",
        )

        logger.info("Received a voice message.")

        voice_file = await message.voice.get_file()
        audio_bytes = await voice_file.download_as_bytearray()

        recognized_text = await transcribe_audio(
            bytes(audio_bytes)
        )

        if not recognized_text:
            await message.reply_text(
                "مش قادر أفهم التسجيل الصوتي. "
                "ممكن تسجل تاني بصوت أوضح؟"
            )
            return

        logger.info(
            "Voice transcription completed: %s",
            recognized_text,
        )

        await message.reply_text(
            f"🎤 فهمت إنك بتقول:\n\n{recognized_text}"
        )

        command = detect_relay_command(recognized_text)

        if command:
            await handle_relay_command(message, command)
            return

        await context.bot.send_chat_action(
            chat_id=message.chat_id,
            action="typing",
        )

        answer = await ask_ai(
            recognized_text,
            conversation_id,
        )

        await send_answer_with_audio(message, answer)

        logger.info("Voice response completed successfully.")

    except Exception as error:
        logger.error(
            "Voice handling error: %s: %s",
            type(error).__name__,
            error,
        )

        await message.reply_text(
            "حصلت مشكلة أثناء معالجة التسجيل الصوتي. "
            "حاول مرة تانية."
        )


def main():
    if not TOKEN:
        raise ValueError(
            "Telegram token is missing in .env"
        )

    if not ALLOWED_USER_ID:
        raise ValueError(
            "Telegram user ID is missing in .env"
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.VOICE,
            handle_voice,
        )
    )

    print("=" * 45)
    print(" SMART AI ASSISTANT IS RUNNING")
    print(" AI Provider: Groq")
    print(" Web Search: Tavily")
    print(" Temporary Memory: Enabled")
    print(" Voice Input: Enabled")
    print(" Voice Output: Enabled")
    print(" ESP32 Speaker: Enabled")
    print(" Relay Control: Enabled")
    print("=" * 45)

    app.run_polling()


if __name__ == "__main__":
    main()
