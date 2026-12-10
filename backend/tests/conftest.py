import sys
from pathlib import Path
from dotenv import load_dotenv

# Ajouter la racine backend au PYTHONPATH
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

# Charger les variables d'environnement
load_dotenv(dotenv_path=backend_dir / ".env")