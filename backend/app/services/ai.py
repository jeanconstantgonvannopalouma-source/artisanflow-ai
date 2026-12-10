from langchain_openai import ChatOpenAI
from app.core.config import get_settings

settings = get_settings()

def get_llm(model_name: str = None, temperature: float = 0.0):
    selected_model = model_name or settings.AI_MODEL_DEFAULT
    return ChatOpenAI(
        model=selected_model,
        temperature=temperature,
        api_key=settings.OPENAI_API_KEY,
    )
