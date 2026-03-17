from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from app.core.config import settings


def get_llm():
    """
    Main LLM for appointment agent.
    Uses ai_provider from .env to pick correct SDK
    """
    if settings.ai_provider == "groq":
        print(f"Using Groq → {settings.ai_model}")
        return ChatGroq(
            model      = settings.ai_model,
            groq_api_key = settings.groq_api_key,
            temperature  = 0,
            max_retries  = 2,
        )
    else:
        print(f"Using OpenRouter → {settings.ai_model}")
        return ChatOpenAI(
            model            = settings.ai_model,
            openai_api_key   = settings.openrouter_api_key,
            openai_api_base  = settings.openrouter_base_url,
            temperature      = 0,
            max_retries      = 2,
        )


def get_translation_llm():
    """
    Lightweight LLM specifically for translation tasks.
    Uses faster/cheaper model — translation doesn't need
    the full power of the main model.

    llama-3.1-8b-instant → fast, free, good translation
    """
    return ChatGroq(
        model        = settings.translation_model,
        groq_api_key = settings.groq_api_key,
        temperature  = 0,      
        max_retries  = 2,
    )