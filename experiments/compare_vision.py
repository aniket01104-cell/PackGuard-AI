import os
import base64
import time
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from google import genai
from google.genai import types

# Project directory and environment variables
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
print("Groq model:", os.getenv("GROQ_MODEL"))
print("Gemini model:", os.getenv("GEMINI_MODEL"))

# Initialize API clients
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

gemini_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Select the first artwork for testing
image_path = ROOT / "data" / "artworks" / "A02_Rosemary_Hair_Growth_Oil.png"

image_bytes = image_path.read_bytes()

# Common prompt for both models
PROMPT = """
You are a cosmetic packaging artwork inspector.

Read the supplied packaging image carefully and extract
the following information:

- Product name
- Net quantity
- MRP
- Inclusive of all taxes declaration
- Batch number
- Manufacturing date
- Expiry date
- Manufacturer name and address
- Manufacturing licence number
- Customer care email
- Customer care phone
- Ingredients in their printed order
- Directions for use
- Cautions
- Marketing claims

Return the extracted information as a JSON object.

Only extract information actually visible in the image.
Do not correct spelling or invent missing information.
Use null for missing or unreadable fields.
Preserve the original wording wherever possible.
Do not include markdown or additional explanations.
"""

# Test Groq
print("\n========== GROQ VISION ==========")

try:
    start = time.perf_counter()

    encoded_image = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    response = groq_client.chat.completions.create(
        model=os.getenv("GROQ_MODEL"),
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": PROMPT
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{encoded_image}"
                        }
                    }
                ]
            }
        ],
        temperature=0
    )

    print(response.choices[0].message.content)
    print(f"\nResponse time: {time.perf_counter() - start:.2f} seconds")

except Exception as e:
    print("Groq error:", type(e).__name__)
    print("Status code:", getattr(e, "status_code", None))


# Test Gemini
print("\n========== GEMINI VISION ==========")

try:
    start = time.perf_counter()

    response = gemini_client.models.generate_content(
        model=os.getenv("GEMINI_MODEL"),
        contents=[
            PROMPT,
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/png"
            )
        ],
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json"
        )
    )

    print(response.text)
    print(f"\nResponse time: {time.perf_counter() - start:.2f} seconds")

except Exception as e:
    print("Gemini error:", type(e).__name__)
    print("Status code:", getattr(e, "code", None))
    print("Error details:", getattr(e, "message", "Unavailable"))