import io
import os
import logging
from typing import Optional
import speech_recognition as sr
from app.core.config import get_settings

logger = logging.getLogger(__name__)

def transcribe_audio_bytes(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    """
    Transcrit un flux audio WAV en texte sans aucune DLL native bloquante.
    100% gratuit, zéro hallucination.
    """
    if not audio_bytes or len(audio_bytes) < 2000:
        logger.info("Fichier audio trop court ou silencieux.")
        return ""

    recognizer = sr.Recognizer()
    
    try:
        audio_file = io.BytesIO(audio_bytes)
        with sr.AudioFile(audio_file) as source:
            # Réduction du bruit ambiant
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            audio_data = recognizer.record(source)

        text = recognizer.recognize_google(audio_data, language="fr-FR")
        logger.info(f"Transcription réussie : '{text}'")
        return text.strip()

    except sr.UnknownValueError:
        logger.warning("Aucune parole intelligible reconnue dans l'enregistrement.")
        return ""
    except sr.RequestError as e:
        logger.error(f"Erreur service vocal : {e}")
        return ""
    except Exception as e:
        logger.error(f"Erreur décodage audio : {e}")
        return ""
