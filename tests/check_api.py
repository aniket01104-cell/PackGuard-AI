import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from google import genai

# Load API keys from the project's .env file
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

# Initialize Groq client
groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# Initialize Gemini client
gemini_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Check Groq connection
print("\n========== GROQ MODELS ==========")

try:
    models = groq_client.models.list()

    for model in models.data:
        print(model.id)

    print("\nGroq connection successful")

except Exception as e:
    print("Groq connection failed:", type(e).__name__)


# Check Gemini connection
print("\n========== GEMINI MODELS ==========")

try:
    for model in gemini_client.models.list():
        print(model.name)

    print("\nGemini connection successful")

except Exception as e:
    print("Gemini connection failed:", type(e).__name__)