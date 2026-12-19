# Asks an AI to explain the finished lineup. It does not choose the players.
# AI citation: this code was written with the help of Claude (Anthropic).

import json
import os
import requests

INSTRUCTIONS = """Explain this fantasy football lineup in one short paragraph of plain
text. Cover the closest start/sit decisions. Use only the facts in the data. Do not
invent injuries, matchups, weather or statistics, and do not suggest a different lineup.
A score of null means the projection is missing."""


def explain(result, week):
    """Return a paragraph, or None if the AI is not available"""
    key = os.environ.get("AI_API_KEY")
    if not key:
        return None

    data = {"week": week, "starters": result["starters"], "bench": result["bench"]}
    try:
        response = requests.post(
            os.environ.get("AI_URL", "https://api.openai.com/v1/chat/completions"),
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": os.environ.get("AI_MODEL", "gpt-5.4-mini"),
                "messages": [
                    {"role": "system", "content": INSTRUCTIONS},
                    {"role": "user", "content": json.dumps(data)},
                ],
            },
            timeout=45,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as error:
        print("AI error:", error)
        return None
