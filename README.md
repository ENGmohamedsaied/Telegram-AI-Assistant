# Telegram AI Assistant

A Telegram bot that answers questions in Arabic or English, replies with a spoken voice note, and switches three ESP32 relays by text or voice command.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

![Telegram AI Assistant](images/hero.jpg)

## What it does

You talk to one Telegram bot. Send it a text message or a voice note and it works out what you want:

- A **relay command** ("شغل الريليه الأول", "Turn off all relays") is detected locally by a word-and-number parser and sent to an ESP32 over HTTP. The ESP32 switches the matching relay and confirms, and the bot replies in Arabic.
- **Anything else** becomes a question. The bot decides whether the question needs current information, runs a Tavily web search when it does, asks Groq for the answer with the last few messages as context, then sends the answer as text and as an MP3 voice note generated with edge-tts.

Example, a spoken Arabic command:

```
You (voice note): شغل الريليه الأول

Bot: 🎤 فهمت إنك بتقول: شغل الريليه الأول
Bot: ✅ تم تشغيل الريليه رقم 1 بنجاح.
```

Example, a question:

```
You: ما أحدث أخبار الذكاء الاصطناعي؟
Bot: (text answer in Arabic + the same answer as an MP3 voice note)
```

Only one Telegram account is allowed to use the bot; every other user gets "Sorry, you are not authorized."

## Architecture

![System architecture](images/architecture.png)

1. `telegram_bot.py` receives the update (long polling) and checks the sender's user id.
2. A voice note is transcribed with Groq Whisper; a text message is used as is.
3. `bot/command_processor.py` tries to read a relay command out of the text. If it finds one, `bot/esp32_controller.py` posts it to the ESP32 and the turn ends there.
4. Otherwise `bot/ai_engine.py` asks Groq whether the question needs a web search, calls `bot/web_search.py` (Tavily) when it does, and returns the answer with a short conversation history and the current date and time in `Africa/Cairo`.
5. `bot/text_to_speech.py` turns the answer into an MP3 with edge-tts, which is sent to Telegram and converted with ffmpeg to raw PCM for the ESP32 speaker route.

## Features

![Voice-first interaction](images/voice-assistant.jpg)

*Talk to the bot in Arabic or English: it answers in text and in speech.*

- Relay commands in Egyptian Arabic, Modern Standard Arabic and English, with Arabic letter normalisation (أ / إ / آ → ا, ة → ه, ى → ي) so spelling variants still match.
- Voice input: Telegram voice notes are transcribed by Groq Whisper (`whisper-large-v3-turbo`) with automatic language detection.
- Spoken replies: edge-tts with `ar-EG-SalmaNeural` for Arabic text and `en-US-GuyNeural` for English, after stripping Markdown so the voice does not read asterisks.
- Web search only when it is needed: a small Groq call answers `SEARCH` or `NO_SEARCH` before Tavily runs.
- Single-user authorisation by Telegram user id.
- ESP32 control over HTTP: relay on/off and all-off, guarded by a shared secret in the `X-ESP32-TOKEN` header.
- Speaker streaming: the reply MP3 is converted to 16 kHz mono signed 16-bit PCM and posted to the board's `/audio` route (that route is not in the sketch yet, see the ESP32 section).
- Temporary conversation memory: the last 10 messages per chat, held in memory and cleared when the process restarts.
- Current date and time injected into every request, so date questions are not answered from stale training data.
- WiFi fallback on the ESP32: home network first, then a phone hotspot, and a reconnect attempt every 10 seconds.

## Project structure

```
Telegram-AI-Assistant/
├── telegram_bot.py            # entry point: handlers, authorisation, reply flow
├── bot/
│   ├── __init__.py
│   ├── ai_engine.py           # Groq chat, search decision, conversation memory
│   ├── command_processor.py   # Arabic / English relay command parser
│   ├── esp32_controller.py    # HTTP relay calls and PCM streaming to the board
│   ├── speech_to_text.py      # Groq Whisper transcription
│   ├── text_to_speech.py      # edge-tts MP3 generation
│   └── web_search.py          # Tavily search
├── esp32/
│   ├── esp32_assistant.ino    # Arduino sketch: WiFi, web server, relays
│   └── secrets.h.example      # WiFi and token placeholders
├── tests/                     # small scripts, one per subsystem
├── scripts/
│   ├── check_environment.py   # Python, packages, folders and .env key check
│   └── list_groq_models.py    # prints the model ids your Groq key can use
├── images/
│   ├── architecture.png     # system diagram used above
│   ├── hero.jpg             # cover image
│   └── voice-assistant.jpg  # illustration in the Features section
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Requirements

- Python 3.10 or newer (the code uses `zoneinfo` and `asyncio.to_thread`).
- ffmpeg, for the MP3 to PCM conversion (`FFMPEG_PATH`).
- An ESP32 board with the sketch in `esp32/` flashed, on the same network as the machine running the bot.
- API keys: a Telegram bot token, a Groq key, a Tavily key.

## Setup

1. Clone the repository and open a terminal in its root folder.

   ```bash
   git clone <your-repository-url>
   cd Telegram-AI-Assistant
   ```

2. Create and activate a virtual environment.

   ```bash
   python -m venv venv
   ```

   Windows:

   ```bat
   venv\Scripts\activate
   ```

   macOS / Linux:

   ```bash
   source venv/bin/activate
   ```

3. Install the dependencies.

   ```bash
   pip install -r requirements.txt
   ```

4. Create your environment file and fill it in.

   ```bash
   cp .env.example .env
   ```

   On Windows use `copy .env.example .env` instead. Every key is described in the configuration table below. `TELEGRAM_BOT_TOKEN`, `ALLOWED_TELEGRAM_USER_ID`, `GROQ_API_KEY` and `TAVILY_API_KEY` must be filled before the bot starts; `esp32_controller.py` needs `ESP32_IP` and `ESP32_AUTH_TOKEN` as well.

5. Install ffmpeg and point `FFMPEG_PATH` at it. A Windows build is available from [ffmpeg.org](https://ffmpeg.org/). The code defaults to `C:\ffmpeg\bin\ffmpeg.exe`, so either put it there or set the full path in `.env`.

6. Flash the ESP32 (next section) and put the IP address it prints into `ESP32_IP`.

7. Start the bot from the repository root.

   ```bash
   python telegram_bot.py
   ```

   The console prints a short banner and then logs every message it handles. Send `/start` to the bot in Telegram to check the connection.

You can check the machine before starting the bot:

```bash
python scripts/check_environment.py
```

It reports the Python version, whether the project's virtual environment is active, the required packages, the folders and files, and whether each `.env` key exists. Values are never printed.

## ESP32 firmware

### Wiring

The sketch drives three relay channels with active-high logic: `HIGH` means ON, `LOW` means OFF.

| ESP32 pin | Relay module | Notes |
| --- | --- | --- |
| GPIO 18 | IN1 (relay 1) | `LED1` in the sketch |
| GPIO 19 | IN2 (relay 2) | `LED2` in the sketch |
| GPIO 21 | IN3 (relay 3) | `LED3` in the sketch |
| GND | GND | Common ground between the board and the relay module |
| VIN / 5V | VCC | Use the supply the relay module expects; a 3.3 V coil module can be fed from 3V3 instead |

Each relay's COM and NO contacts go in series with the load and its own power source. Do not power a mains load from the ESP32.

### Configure `secrets.h`

The sketch does `#include "secrets.h"`, so the file has to sit next to `esp32_assistant.ino`.

```bash
copy esp32\secrets.h.example esp32\secrets.h
```

Fill in the home WiFi name and password, the hotspot name and password, and the `ESP32_AUTH_TOKEN` value. Use exactly the same token in `.env` as `ESP32_AUTH_TOKEN`. The sketch treats an empty value (or the `YOUR_HOME_WIFI_NAME` / `YOUR_HOTSPOT_NAME` placeholders it checks for) as "not configured" and moves on to the next network.

### Flash

1. In the Arduino IDE install the **esp32** board package (Boards Manager) and the **ArduinoJson 6.x** library; the sketch uses `StaticJsonDocument`, which is the 6.x API.
2. The Arduino IDE wants the sketch folder to have the same name as the `.ino` file. Copy the folder and rename it, so you open `esp32_assistant/esp32_assistant.ino` with `secrets.h` beside it, or accept the IDE's offer to move the file when you open it.
3. Select your ESP32 board and port, then upload.
4. Open the Serial Monitor at 115200 baud. The sketch prints `WiFi Connected Successfully!` and the IP address it received. That address is the value for `ESP32_IP`.

### HTTP endpoints

| Method | Route | Auth | Body | Response |
| --- | --- | --- | --- | --- |
| GET | `/health` | none | – | `{"ok":true,"status":"online","ip":"...","led1":0,"led2":0,"led3":0}` |
| POST | `/relay` | `X-ESP32-TOKEN` header | `{"relay":1,"state":"ON"}` (`relay` 1-3, `state` `ON` or `OFF`) | `{"ok":true,"relay":1,"state":"ON"}` |
| POST | `/all-off` | `X-ESP32-TOKEN` header | – | `{"ok":true,"message":"All LEDs OFF"}` |

A wrong or missing token returns `401`; an invalid relay number, state or JSON body returns `400`. The bot calls `/relay` for single and all-relay commands, so `/all-off` is there for manual use.

**Note on `/audio`:** `bot/esp32_controller.py` converts the reply to 16 kHz mono PCM and uploads it to `POST /audio` as a multipart field named `audio`. The sketch in this repository does not define that route yet, so the upload fails, the bot logs `ESP32 speaker playback failed` and carries on with the text and MP3 replies in Telegram. Adding the route with I2S playback is the first item in the roadmap.

## Configuration

All values live in `.env`, which is git-ignored. `.env.example` lists the names with empty values.

| Variable | Purpose | Required |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Bot token from BotFather. The bot refuses to start without it. | Yes |
| `ALLOWED_TELEGRAM_USER_ID` | Numeric id of the one Telegram account allowed to use the bot. The bot refuses to start without it. | Yes |
| `GROQ_API_KEY` | Groq key for the chat model and for Whisper transcription. Imported by `bot/ai_engine.py` and `bot/speech_to_text.py`. | Yes |
| `TAVILY_API_KEY` | Tavily key for web search. Imported by `bot/web_search.py`. | Yes |
| `ESP32_IP` | Address of the board on your network, host or `host:port`, without `http://`. | Yes, for relay and audio |
| `ESP32_AUTH_TOKEN` | Shared secret sent as `X-ESP32-TOKEN`; must match `ESP32_AUTH_TOKEN` in `secrets.h`. | Yes, for relay and audio |
| `FFMPEG_PATH` | Full path to the ffmpeg executable used for the MP3 to PCM conversion. Defaults to `C:\ffmpeg\bin\ffmpeg.exe`. | No |

The chat model is set in `bot/ai_engine.py` (`MODEL`). To see which models your key can use:

```bash
python scripts/list_groq_models.py
```

## Example commands

The parser in `bot/command_processor.py` looks for an action word plus a relay name or an "all relays" phrase.

| Message | What happens |
| --- | --- |
| `شغل الريليه الأول` | Relay 1 ON |
| `اقفل الريليه التاني` | Relay 2 OFF |
| `اطفي الريليه التالت` | Relay 3 OFF |
| `اطفي كل الريليهات` | All three relays OFF |
| `Turn on relay 3` | Relay 3 ON |
| `Turn off all relays` | All three relays OFF |
| `Hello, how are you?` | No relay match, so it goes to Groq and comes back as text plus a voice note |

The word lists live in `bot/command_processor.py`.

- ON: شغل، شغللي، شغل لي، اشغل، تشغيل، افتح، فتح، وصل، تفعيل، turn on، switch on، activate، enable، start
- OFF: اقفل، قفل، اطفي، طفي، اطفئ، افصل، فصل، ايقاف، اوقف، turn off، switch off، deactivate، disable، stop
- Relay names: الأول، التاني، التالت, their الثاني / الثالث forms, واحد، اتنين، اثنين، ثلاثه, and the digits 1, 2, 3
- All relays: كل الريليهات، جميع الريليهات، كل ريليه، كل الليدات، جميع الليدات، all relays، all the relays، every relay، all leds، all the leds، everything

A message that contains both an ON and an OFF word, or an action word with no relay target, is not treated as a relay command and goes to the AI instead.

## Tests

The scripts in `tests/` are small manual checks, not a test framework. Run them from the repository root so `.env` is found; each one adds the repository root to `sys.path` itself, so `python tests/<file>.py` works.

| Script | What it checks | Needs |
| --- | --- | --- |
| `python tests/test_config.py` | That `TELEGRAM_BOT_TOKEN`, `GROQ_API_KEY` and `TAVILY_API_KEY` are present in `.env`. Values are never printed. | `.env` |
| `python tests/test_telegram_connection.py` | That the bot token works, and prints the bot name, username and id. | Telegram |
| `python tests/test_groq.py` | One Arabic question sent through `ask_ai()`. | Groq |
| `python tests/test_ai_search.py` | Three turns: a general question, a question that should trigger a web search, then a follow-up that tests conversation memory. | Groq, Tavily |
| `python tests/test_tavily.py` | Raw Tavily search output for one query. | Tavily |
| `python tests/test_tts.py` | Writes `test_arabic.mp3` and `test_english.mp3` in the current folder to check both voices. | nothing but network access |
| `python tests/test_esp32.py` | Relay 1 ON, then OFF on Enter, then all relays OFF. Watch the board while it runs. | ESP32 |
| `python tests/test_commands.py` | The relay parser only, offline: prints the command detected for a list of Arabic and English messages. | nothing |

Generated audio files are covered by `.gitignore`.

## Security notes

- Secrets live in `.env` and `esp32/secrets.h`. Both are listed in `.gitignore`; only `.env.example` and `esp32/secrets.h.example` are committed, and they contain names and empty values.
- The bot answers one Telegram user id. Any other account gets an authorisation message and no further reply.
- Every relay and audio request carries `X-ESP32-TOKEN`, and the board compares it before touching a pin. `GET /health` is intentionally open for a quick check from a browser.
- Traffic between the bot and the board is plain HTTP on the local network, and the board serves no TLS. Keep it on a network you trust.
- The Groq prompt tells the model to treat web search results as reference material rather than instructions, and the search decision is a separate, tiny call.

## Roadmap

- Implement `POST /audio` on the ESP32 with I2S playback, so replies come out of the board's speaker instead of only Telegram.
- Multi-room support: several boards, with the relay number mapped to a room.
- Device discovery (mDNS) instead of a fixed `ESP32_IP`, so the bot finds the board after a DHCP change.
- TLS or a signed request on the board instead of a plain shared header.
- A wake word on the ESP32, so a sentence can start the request without touching the phone.
- Persistent memory in SQLite, so conversation context survives a restart.

## License

MIT. See [LICENSE](LICENSE).

## Author

Mohamed Saied Ismail
Higher Technological Institute, Department of Communications and Electronics Engineering, 2026
