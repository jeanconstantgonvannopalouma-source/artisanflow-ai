import io
import os
import logging
from app.core.config import get_settings

logger = logging.getLogger(__name__)

def transcribe_audio_bytes(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    """
    Transcrit un flux audio WAV en texte de manière sécurisée et lazy.
    """
    if not audio_bytes or len(audio_bytes) < 2000:
        logger.info("Fichier audio trop court ou silencieux.")
        return ""

    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        audio_file = io.BytesIO(audio_bytes)
        with sr.AudioFile(audio_file) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            audio_data = recognizer.record(source)

        text = recognizer.recognize_google(audio_data, language="fr-FR")
        logger.info(f"Transcription réussie : '{text}'")
        return text.strip()
    except ImportError:
        logger.warning("speech_recognition non installé.")
        return ""
    except Exception as e:
        logger.error(f"Erreur transcription audio : {e}")
        return ""
