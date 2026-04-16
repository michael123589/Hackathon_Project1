from google import genai
from google.genai import types
import json, time, asyncio

with open('config.json', 'r') as f:
    data = json.load(f)
keys_list = data.get('keys', [])

async def ask(prompt, better=False, temp=0.25):
    model_id = "gemini-2.5-flash-lite"
    if better is True:
        model_id = "gemini-2.5-flash"
    if better is None:
        model_id = "gemini-3-flash-preview"

    while True:
        for key in keys_list:
            try:
                client = genai.Client(api_key=key)
                response = client.models.generate_content(
                    model=model_id,
                    contents=[prompt],
                    config=types.GenerateContentConfig(
                        temperature=temp,
                        thinking_config=types.ThinkingConfig(
                            include_thoughts=True
                        )
                    )
                )

                for part in response.candidates[0].content.parts:
                    if not part.text:
                        continue
                    if not part.thought:
                        return part.text

            except Exception as e:
                continue

        print("All keys failed!! Retrying in 5 seconds...")
        await asyncio.sleep(5)