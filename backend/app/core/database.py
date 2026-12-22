"""
Module de compatibilité SQLAlchemy.

La configuration principale est définie dans app.database.

Ce fichier conserve les anciens chemins d'import
sans créer un second moteur SQLAlchemy.
"""

from app.database import engine, SessionLocal, Base, get_db

__all__ = [
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
]
