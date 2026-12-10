import axios from 'axios';

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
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

// Traitement de la voix (audio blob WAV / WebM)
export const processVoice = async (audioBlob: Blob, tenantId: string) => {
  const formData = new FormData();
  formData.append('file', audioBlob, 'voice_note.wav');
  formData.append('tenant_id', tenantId);
  return api.post('/documents/process-voice', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// Upload de fichier (PDF / Image)
export const uploadFile = async (file: File, tenantId: string) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('tenant_id', tenantId);
  return api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// Compatibilité
(api as any).processText = processText;
(api as any).processVoice = processVoice;
(api as any).uploadFile = uploadFile;
(api as any).API_BASE = API_BASE;

export default api;