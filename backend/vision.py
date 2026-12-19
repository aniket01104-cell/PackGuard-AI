import os
import json
import base64
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = os.getenv("GROQ_MODEL")

PROMPT = """
You are a cosmetic packaging artwork inspector.

Inspect both the front and back of the supplied artwork.

Extract the information using exactly these JSON keys:

{
    "brand": null,
    "product_name": null,
    "product_variant": null,
    "net_quantity": null,
    "mrp": null,
    "inclusive_of_all_taxes_declaration": null,
    "batch_number": null,
    "manufacturing_date": null,
    "expiry_date": null,
    "manufacturer_name_and_address": null,
    "manufacturing_licence_number": null,
    "customer_care_email": null,
    "customer_care_phone": null,
    "ingredients": [],
    "directions_for_use": null,
    "cautions": null,
    "marketing_claims": []
}

Instructions:
- Extract only information visible in the artwork.
- Separate the brand, product name and product variant.
- Do not include the brand or variant in the product name.
- Preserve original spelling, including spelling mistakes.
- Preserve ingredients in their printed order.
- Do not correct incorrect prices or quantities.
- Do not invent missing information.
- Use null for missing or unreadable text fields.
- Use empty lists for missing ingredients or claims.
- Do not classify product variants as marketing claims.
- Return only a valid JSON object.
"""


def clean_json(raw_text):
    """Remove Markdown formatting and parse JSON."""

    text = raw_text.strip()

    if text.startswith("```json"):
        text = text[7:]

    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    result = json.loads(text.strip())

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")

    return result


def extract_artwork(image_bytes, mime_type="image/png"):
    """Extract packaging information using AI vision."""

    encoded_image = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    response = client.chat.completions.create(
        model=MODEL,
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
                            "url": (
                                f"data:{mime_type};base64,"
                                f"{encoded_image}"
                            )
                        }
                    }
                ]
            }
        ],
        temperature=0
    )

    raw_text = response.choices[0].message.content

    if not raw_text:
        raise ValueError("AI returned an empty response")

    return clean_json(raw_text)