
import re

RELAY_NAMES = {
    "الاول": 1, "واحد": 1, "1": 1,
    "التاني": 2, "الثاني": 2, "اتنين": 2, "اثنين": 2, "2": 2,
    "التالت": 3, "الثالث": 3, "ثلاثه": 3, "3": 3,
}

ON_WORDS = [
    "شغل", "شغللي", "شغل لي", "اشغل", "تشغيل",
    "افتح", "فتح", "وصل", "تفعيل",
    "turn on", "switch on", "activate", "enable",
    "start",
]

OFF_WORDS = [
    "اقفل", "قفل", "اطفي", "طفي", "اطفئ",
    "افصل", "فصل", "ايقاف", "اوقف",
    "turn off", "switch off", "deactivate",
    "disable", "stop",
]


def normalize_text(text: str) -> str:
    text = text.lower().strip()

    text = text.replace("أ", "ا")
    text = text.replace("إ", "ا")
    text = text.replace("آ", "ا")
    text = text.replace("ة", "ه")
    text = text.replace("ى", "ي")

    text = re.sub(r"[،,!.؟?]", " ", text)
    return " ".join(text.split())


def contains_phrase(text, phrase):
    phrase = normalize_text(phrase)
    return re.search(
        rf"(?<!\w){re.escape(phrase)}(?!\w)",
        text
    ) is not None


def detect_action(text):
    on_found = any(contains_phrase(text, word) for word in ON_WORDS)
    off_found = any(contains_phrase(text, word) for word in OFF_WORDS)

    if on_found == off_found:
        return None

    return "ON" if on_found else "OFF"


def detect_relay_command(text: str):
    normalized = normalize_text(text)

    if not normalized:
        return None

    action = detect_action(normalized)

    if action is None:
        return None

    # Detect commands targeting all relays
    all_targets = [
        "كل الريليهات",
        "جميع الريليهات",
        "كل ريليه",
        "كل الليدات",
        "جميع الليدات",
        "all relays",
        "all the relays",
        "every relay",
        "all leds",
        "all the leds",
        "everything",
    ]

    if any(contains_phrase(normalized, target) for target in all_targets):
        return {
            "type": "all_relays",
            "state": action,
        }

    # Detect a specific relay number
    for name, relay_number in RELAY_NAMES.items():
        if contains_phrase(normalized, name):
            return {
                "type": "relay",
                "relay": relay_number,
                "state": action,
            }

    return None
