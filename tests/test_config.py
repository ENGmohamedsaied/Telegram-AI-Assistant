
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

required_keys = [
    "TELEGRAM_BOT_TOKEN",
    "GROQ_API_KEY",
    "TAVILY_API_KEY",
]

print("=" * 45)
print(" TELEGRAM AI ASSISTANT - CONFIG TEST")
print("=" * 45)

all_ok = True

for key in required_keys:
    value = os.getenv(key)

    if value and value.strip():
        print(f"[OK] {key} is loaded")
    else:
        print(f"[FAIL] {key} is missing or empty")
        all_ok = False

print("=" * 45)

if all_ok:
    print("SUCCESS: All three API keys loaded!")
else:
    print("ERROR: Please check your .env file.")
