import axios from 'axios';
import { createClient } from '../lib/supabase/client';

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 🔒 Intercepteur : génère le client Supabase et injecte le token dans chaque requête
api.interceptors.request.use(async (config) => {
  try {
    const supabase = createClient();
    const { data: { session } } = await supabase.auth.getSession();
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`;
    }
  } catch (error) {
    console.warn("Impossible de récupérer la session Supabase:", error);
  }
  return config;
});

/**
 * Fonctions d'Ingestion Multi-Format
 */
export const processText = async (text: string, tenantId: string) => {
  return api.post('/documents/process-text', {
    text,
    tenant_id: tenantId
  });
};

export const processVoice = async (audioBlob: Blob, tenantId: string) => {
  const formData = new FormData();
  formData.append('file', audioBlob, 'voice_note.wav');
  formData.append('tenant_id', tenantId);
  return api.post('/documents/process-voice', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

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