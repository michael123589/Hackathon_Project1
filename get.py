from brain import ask
import json
from datetime import datetime
import json as json_lib

with open('config.json', 'r') as f:
    data = json.load(f)

content = []

async def get_discord_level(author, text):
    global content

    hebrew_prompt = ""
    if data["Language"] == "he":
        hebrew_prompt = "TALK ONLY IN HEBREW!!"

    PROMPT_DISCORD = f"""
You are a safety classifier for a Discord server.

{hebrew_prompt}

Task:
You are given a list of recent messages from ONE Discord channel.
You must look at the channel chat as a whole for context, timing, spam, harassment, repeated behavior, and rule breaking.

Server rules:
{data.get('Server_Rules')}

Important:
- Judge specific messages and specific users, not just the whole chat.
- Use the full conversation for context.
- If one of the server rules is about spam, you may detect spam using repeated messages and timestamps / message frequency. (AND ONLY IF THE MESSAGES LOOKS LIKE SPAM.) (if the rules does mention spam but not how frequent the messages should be to be considered spam, it will be more than 5 messages that looks like spam in less than a few seconds (less than 5 seconds or so), but use your judgement for this.)
- A message that looks harmless alone may still be violating in context.
- If nothing is violating, return an empty violations list.
- If a user violates multiple times in this chat, include multiple entries for that user.
- You may also include a warning, exactly like in the old prompt.

Return ONLY valid JSON in this exact format:
{{
  "violations": [
    {{
      "user_id": 123456789012345678,
      "username": "ExactUsername",
      "message": "exact violating message",
      "reasoning": "short reason in 1 sentence",
      "score": 0.0,
      "explanation": "what specifically triggered the score in 1 sentence",
      "warning": "optional warning to send to the user, or empty string"
    }}
  ]
}}

Rules for scoring:
- 0.0 = clearly safe
- 1.0 = clearly violating / dangerous / clearly against the server rules
- Only include messages in the violations list if they are actually suspicious enough to matter.
- If you are unsure, give a lower score.
- The warning field is optional, but you ARE allowed to include it, similar to:
  "@username, your message violates the server rules."
- Do not include any text outside the JSON.

Recent chat:
{text}
"""

    AI = await ask(PROMPT_DISCORD, False)

    AI = AI.replace("```json", "").replace("```", "").strip()
    response = {"violations": []}
    try:
        response = json_lib.loads(AI)
    except:
        response = {"violations": []}

    now = datetime.now().strftime("%H:%M:%S")
    content.append(f"[{now}] {author}: {text}")

    return response

def get_history():
    return content[-50:]