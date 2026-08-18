import json

from groq import Groq
from django.conf import settings


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def analyze_document(text):

    prompt = f"""
Analyze the following document.

Return ONLY valid JSON.

The JSON must have exactly these fields:

- title: string
- summary: string
- keywords: array of strings
- language: string
- word_count: integer

Example:

{{
    "title": "Document Title",
    "summary": "Short summary",
    "keywords": ["Python", "Django"],
    "language": "English",
    "word_count": 100
}}

Do not use markdown.
Do not use ```json.
Do not add any explanation.

DOCUMENT:

{text[:15000]}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    content = response.choices[0].message.content

    print("========== GROQ RESPONSE ==========")
    print(content)
    print("===================================")

    return content