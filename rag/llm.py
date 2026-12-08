from langchain_google_genai import (
    ChatGoogleGenerativeAI
)

from .config import (
    GEMINI_MODEL,
    GOOGLE_API_KEY
)


def get_llm():
    try:
        return ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2,
            max_output_tokens=280,
            thinking_budget=0,
        )
    except TypeError:
        # Fallback if installed langchain-google-genai version or model doesn't accept thinking_budget
        return ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2,
            max_output_tokens=280,
        )