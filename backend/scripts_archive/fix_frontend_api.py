# backend/fix_frontend_api.py
from pathlib import Path

# Détection du chemin racine
root = Path.cwd()
frontend_dir = root.parent / 'frontend' if root.name == 'backend' else root / 'frontend'
api_service_path = frontend_dir / 'src' / 'services' / 'api.ts'

# Code complet pour le service API avec les fonctions d'ingestion
api_service_code = """import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000/api/v1';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Fonctions d'Ingestion Multi-Format
 */

// Traitement du texte brut
export const processText = async (text: string, tenantId: string) => {
  return api.post('/documents/process-text', {
    text,
    tenant_id: tenantId
  });
};

// Traitement de la voix (audio blob)
export const processVoice = async (audioBlob: Blob, tenantId: string) => {
  const formData = new FormData();
  formData.append('file', audioBlob, 'voice_note.webm');
  formData.append('tenant_id', tenantId);
  
  return api.post('/documents/process-voice', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// Upload de fichier (PDF/Image)
export const uploadFile = async (file: File, tenantId: string) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('tenant_id', tenantId);
  
  return api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// On ajoute les fonctions à l'objet api pour la compatibilité avec l'appel api.processText
(api as any).processText = processText;
(api as any).processVoice = processVoice;
(api as any).uploadFile = uploadFile;

export default api;
"""

if not api_service_path.parent.exists():
    api_service_path.parent.mkdir(parents=True, exist_ok=True)

api_service_path.write_text(api_service_code, encoding='utf-8')

print(f"--- MISE A JOUR DU SERVICE API TERMINEE ---")
print(f"Fichier : {api_service_path}")
print(f"La fonction processText est maintenant disponible pour le frontend.")