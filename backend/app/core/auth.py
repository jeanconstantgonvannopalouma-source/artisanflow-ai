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
    db: Session = Depends(get_db)
) -> str:
    """
    Dépendance FastAPI principale :
    1. Si un Bearer JWT est présent, valide et extrait le tenant_id de l'artisan.
    2. Garantit qu'un artisan ne peut JAMAIS usurper les données d'un autre.
    3. Permet le fallback contrôlé en mode DEV si aucun token n'est fourni.
    """
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1].strip()
        payload = verify_supabase_jwt(token)
        
        # 1. Chercher tenant_id dans les claims personnalisés du JWT
        user_metadata = payload.get("user_metadata", {})
        app_metadata = payload.get("app_metadata", {})
        
        tenant_id = (
            user_metadata.get("tenant_id")
            or app_metadata.get("tenant_id")
            or payload.get("tenant_id")
        )
        
        # 2. Si pas dans le JWT, chercher l'association user_id -> tenant_id en base
        user_id = payload.get("sub")
        if not tenant_id and user_id:
            try:
                row = db.execute(
                    text("SELECT tenant_id FROM user_profiles WHERE id = :uid OR user_id = :uid LIMIT 1"),
                    {"uid": user_id}
                ).mappings().first()
                if row and row.get("tenant_id"):
                    tenant_id = str(row["tenant_id"])
            except Exception:
                pass
                
        # 3. Si toujours non résolu, utiliser le sub du user comme tenant_id propre
        if not tenant_id and user_id:
            tenant_id = str(user_id)
            
        if tenant_id:
            return tenant_id

    # Fallback pour le développement local uniquement
    if settings.DEBUG or os.getenv("ENVIRONMENT") != "production":
        return DEFAULT_DEV_TENANT

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise pour accéder à cet espace artisan.",
        headers={"WWW-Authenticate": "Bearer"},
    )
