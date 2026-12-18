
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

try:
    models = client.models.list()

    print("AVAILABLE GROQ MODELS")
    print("-" * 40)

    for model in models.data:
        print(model.id)

except Exception as error:
    print("Error:", type(error).__name__, error)
