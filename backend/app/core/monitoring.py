import os
import logging

logger = logging.getLogger("artisanflow.monitoring")

def init_sentry():
    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return
    try:
        import sentry_sdk
        sentry_sdk.init(
            dsn=dsn,
            traces_sample_rate=0.1,
        )
        logger.info("Sentry initialisé.")
    except ImportError:
        logger.warning("Sentry DSN configuré mais sentry-sdk non installé.")
    except Exception as e:
        logger.error(f"Erreur init Sentry : {e}")
