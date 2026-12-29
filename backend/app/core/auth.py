import os
import logging
from typing import Optional
from uuid import UUID
from fastapi import Depends, HTTPException, Header, status
from sqlalchemy.orm import Session
from sqlalchemy import text
import jwt
from jwt.exceptions import PyJWTError

from app.database import get_db
from app.core.config import get_settings

logger = logging.getLogger("artisanflow.auth")
settings = get_settings()

DEFAULT_DEV_TENANT = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

# Récupération du secret Supabase JWT ou clé de vérification
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

def verify_supabase_jwt(token: str) -> dict:
    """
    Vérifie et décode cryptographiquement le JWT Supabase.
    """
    try:
        # Supabase utilise l'algorithme HS256 par défaut
        # Si le JWT secret est configuré, on valide la signature
        if SUPABASE_JWT_SECRET and len(SUPABASE_JWT_SECRET) > 10:
            payload = jwt.decode(
                token,
                SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                options={"verify_aud": False}
            )
        else:
            # Fallback décodage non vérifié si le secret n'est pas encore renseigné en local
            payload = jwt.decode(token, options={"verify_signature": False})
        return payload
    except PyJWTError as e:
        logger.warning(f"JWT invalide : {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token d'authentification invalide ou expiré.",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_tenant_id(
    authorization: Optional[str] = Header(None),
    tenant_id_query: Optional[str] = Header(None, alias="X-Tenant-ID"),
    db: Session = Depends(get_db)
) -> str:
    """
    Dépendance FastAPI principale (mode Multi-tenant Artisan) :
    1. Si un Bearer JWT valide est présent, extrait le tenant_id de l'artisan connecté
       depuis le user_metadata ou app_metadata (inséré par le trigger Supabase).
    2. Si le tenant_id n'est pas dans le metadata, lookup dans la table public.users
       via l'auth_id (sub) du JWT.
    3. Si aucun tenant valide trouvé, lève une erreur 401 pour forcer la configuration.

    NOTE: Plus de retour par défaut DEFAULT_DEV_TENANT — chaque utilisateur doit avoir
    son propre tenant créé par le trigger handle_new_user() lors de l'inscription.
    """
    if authorization and authorization.startswith("Bearer "):
        try:
            token = authorization.split(" ")[1].strip()
            # Si le token est un token factice ou de test anonyme, on bascule direct sur le tenant par défaut
            if token and token != "undefined" and token != "null" and len(token) > 20:
                payload = verify_supabase_jwt(token)

                user_metadata = payload.get("user_metadata", {})
                app_metadata = payload.get("app_metadata", {})

                # Essayer d'extraire du user_metadata ou app_metadata (rempli par le trigger Supabase)
                tenant_id = (
                    user_metadata.get("tenant_id")
                    or app_metadata.get("tenant_id")
                    or payload.get("tenant_id")
                )

                # Si trouvé dans le metadata JWT, le retourner directement
                if tenant_id:
                    return str(tenant_id)

                # SINON, essayer de lookup dans la table public.users via auth_id (sub)
                user_id = payload.get("sub")
                if user_id:
                    row = db.execute(
                        text("SELECT tenant_id FROM public.users WHERE auth_id = :uid LIMIT 1"),
                        {"uid": user_id}
                    ).mappings().first()
                    if row and row.get("tenant_id"):
                        return str(row["tenant_id"])

        except Exception as e:
            logger.warning(f"Échec décodage token, passage en mode anonyme/sandbox : {e}")
            # Continuer vers l'exception levée ci-dessous

    # PLUS AUCUN retour par défaut DEFAULT_DEV_TENANT
    # Chaque utilisateur DOIT avoir son propre tenant_id — lever une erreur pour forcer la config
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiant de tenant requis. Veuillez vous connecter ou compléter l'onboarding.",
        headers={"WWW-Authenticate": "Bearer"},
    )
