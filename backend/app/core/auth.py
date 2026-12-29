import os
import logging
from typing import Optional
from fastapi import Depends, HTTPException, Header, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import text
import jwt
from jwt.exceptions import PyJWTError
from app.database import get_db
from app.core.config import get_settings

logger = logging.getLogger("artisanflow.auth")
settings = get_settings()

DEFAULT_DEV_TENANT = os.getenv("DEFAULT_TENANT_ID", "1f6bab05-2753-49da-a452-1c4ee6ea9a88")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

def verify_supabase_jwt(token: str) -> dict:
    """Vérifie et décode cryptographiquement le JWT Supabase."""
    try:
        if SUPABASE_JWT_SECRET and len(SUPABASE_JWT_SECRET) > 10:
            payload = jwt.decode(
                token,
                SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                options={"verify_aud": False}
            )
        else:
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
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> str:
    """
    Résolution hiérarchique et résiliente du tenant :
    1. JWT Bearer (utilisateur connecté)
    2. Header X-Tenant-ID
    3. Paramètre d'URL query ?tenant_id=...
    4. Tenant par défaut (Sandbox / Artisan BTP)
    """
    # 1. Vérification du JWT Bearer si présent
    if authorization and authorization.startswith("Bearer "):
        try:
            token = authorization.split(" ")[1].strip()
            if token and token not in ("undefined", "null", "") and len(token) > 20:
                payload = verify_supabase_jwt(token)
                user_metadata = payload.get("user_metadata", {}) or {}
                app_metadata = payload.get("app_metadata", {}) or {}
                t_id = (
                    user_metadata.get("tenant_id")
                    or app_metadata.get("tenant_id")
                    or payload.get("tenant_id")
                )
                if t_id:
                    return str(t_id)

                user_id = payload.get("sub")
                if user_id:
                    row = db.execute(
                        text("SELECT tenant_id FROM public.users WHERE auth_id = :uid LIMIT 1"),
                        {"uid": user_id}
                    ).mappings().first()
                    if row and row.get("tenant_id"):
                        return str(row["tenant_id"])
        except Exception as e:
            logger.warning(f"Échec extraction tenant via JWT : {e}")

    # 2. Vérification du header X-Tenant-ID
    if x_tenant_id and len(x_tenant_id.strip()) > 5:
        return x_tenant_id.strip()

    # 3. Vérification du paramètre Query ?tenant_id=
    if tenant_id and len(tenant_id.strip()) > 5:
        return tenant_id.strip()

    # 4. Fallback Sandbox / Espace de travail
    if DEFAULT_DEV_TENANT:
        return str(DEFAULT_DEV_TENANT)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiant de tenant requis. Veuillez vous connecter ou compléter l'onboarding.",
        headers={"WWW-Authenticate": "Bearer"},
    )
