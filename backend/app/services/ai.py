from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from app.core.config import get_settings
import os
import logging

logger = logging.getLogger("artisanflow.ai")
settings = get_settings()

def get_llm(model_name: str = None, temperature: float = 0.0):
    """
    Fournit le LLM avec Gemini (Google) en priorité absolue,
    et bascule sur OpenAI en secours si Gemini n'est pas configuré.
    """
    google_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    # 1. Priorité à Gemini / Google GenAI
    if google_key:
        chosen_model = model_name or "gemini-1.5-flash"
        logger.info(f"[LLM] Utilisation de Google Gemini ({chosen_model})")
        return ChatGoogleGenerativeAI(
            model=chosen_model,
            temperature=temperature,
            google_api_key=google_key
        )

    # 2. Secours sur OpenAI si disponible
    elif openai_key:
        chosen_model = model_name or "gpt-4o-mini"
        logger.info(f"[LLM] Gemini non configuré, basculement sur OpenAI ({chosen_model})")
        return ChatOpenAI(
            model=chosen_model,
            temperature=temperature,
            api_key=openai_key,
        )

    else:
        # Aucun LLM configuré, on renvoie Gemini par défaut (laissera lever l'erreur d'auth appropriée)
        logger.warning("[LLM] Aucune clé API détectée (ni Gemini ni OpenAI). Utilisation de gemini-1.5-flash par défaut.")
        return ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            temperature=temperature
        )
