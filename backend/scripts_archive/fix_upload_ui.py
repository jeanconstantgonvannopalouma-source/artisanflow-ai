import os

# Détecter le chemin correct du fichier
current_dir = os.getcwd()
if os.path.basename(current_dir) == "backend":
    file_path = os.path.join("..", "frontend", "src", "components", "UploadZone.tsx")
else:
    file_path = os.path.join("frontend", "src", "components", "UploadZone.tsx")

if not os.path.exists(os.path.dirname(file_path)):
    print(f"ERREUR : Le dossier {os.path.dirname(file_path)} n'existe pas.")
    exit(1)

content = """
import React, { useState, useCallback, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Mic, FileText, CheckCircle, Loader2, XCircle, Clock } from 'lucide-react';
import api from '../services/api';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

interface ProcessResult {
  status: string;
  invoice_number?: string;
  client_name?: string;
  total_ttc?: number;
  transcribed_text?: string;
  message?: string;
}

const UploadZone: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'file' | 'voice' | 'text'>('file');
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<ProcessResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  const [isRecording, setIsRecording] = useState(false);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    let interval: any;
    if (isRecording) {
      interval = setInterval(() => setSeconds(s => s + 1), 1000);
    } else {
      setSeconds(0);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return;
    setIsProcessing(true);
    setError(null);
    setResult(null);
    try {
      const file = acceptedFiles[0];
      const response = await api.uploadFile(file, TENANT_ID);
      setResult(response.data);
      setTimeout(() => window.dispatchEvent(new Event('refreshDashboard')), 2000);
    } catch (err) {
      setError("Erreur lors de l'analyse du fichier.");
    } finally {
      setIsProcessing(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ 
    onDrop,
    noClick: false,
    accept: { 'application/pdf': ['.pdf'], 'image/jpeg': ['.jpg'], 'image/png': ['.png'] },
    multiple: false
  });

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: any[] = [];
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        const audioBlob = new Blob(chunks, { type: 'audio/webm' });
        const file = new File([audioBlob], 'dictation.webm', { type: 'audio/webm' });
        setIsProcessing(true);
        try {
          const res = await api.processVoice(file, TENANT_ID);
          setResult(res.data);
          setTimeout(() => window.dispatchEvent(new Event('refreshDashboard')), 2000);
        } catch (e) { setError('Erreur voix'); }
        finally { setIsProcessing(false); }
        stream.getTracks().forEach(t => t.stop());
      };
      recorder.start();
      setMediaRecorder(recorder);
      setIsRecording(true);
    } catch (e) { setError('Micro non accessible'); }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      <div className="flex border-b border-slate-200">
        <button onClick={() => {setActiveTab('file'); setResult(null);}} className={`flex-1 py-4 flex items-center justify-center gap-2 text-sm font-medium ${activeTab === 'file' ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50' : 'text-slate-500'}`}><Upload size={18}/>Fichier (PDF / Scan)</button>
        <button onClick={() => {setActiveTab('voice'); setResult(null);}} className={`flex-1 py-4 flex items-center justify-center gap-2 text-sm font-medium ${activeTab === 'voice' ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50' : 'text-slate-500'}`}><Mic size={18}/>Dictée Vocale</button>
        <button onClick={() => {setActiveTab('text'); setResult(null);}} className={`flex-1 py-4 flex items-center justify-center gap-2 text-sm font-medium ${activeTab === 'text' ? 'text-blue-600 border-b-2 border-blue-600 bg-blue-50' : 'text-slate-500'}`}><FileText size={18}/>Saisie Rapide</button>
      </div>

      <div className="p-8">
        {activeTab === 'file' && (
          <div {...getRootProps()} className={`border-2 border-dashed rounded-xl p-12 transition-all cursor-pointer flex flex-col items-center justify-center min-h-[250px] ${isDragActive ? 'border-blue-400 bg-blue-50' : 'border-slate-300 hover:border-blue-400 hover:bg-slate-50'}`}>
            <input {...getInputProps()} />
            <div className="w-16 h-16 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center mb-4"><Upload size={32} /></div>
            <h3 className="text-xl font-semibold mb-2 text-slate-800">Glissez-déposez ou cliquez ici</h3>
            <p className="text-slate-500 text-center">PDF, JPG, PNG (Max 25 Mo)</p>
          </div>
        )}

        {activeTab === 'voice' && (
          <div className="flex flex-col items-center py-8">
            <div className={`w-20 h-20 rounded-full flex items-center justify-center mb-4 ${isRecording ? 'bg-red-100 text-red-600 animate-pulse' : 'bg-blue-100 text-blue-600'}`}><Mic size={32}/></div>
            <button onClick={isRecording ? () => mediaRecorder?.stop() : startRecording} className={`px-8 py-3 rounded-full font-bold ${isRecording ? 'bg-red-600 text-white' : 'bg-blue-600 text-white'}`}>
              {isRecording ? 'Arrêter' : 'Démarrer le Micro'}
            </button>
          </div>
        )}

        {isProcessing && <div className="mt-4 p-4 bg-blue-50 text-blue-600 rounded-lg flex items-center justify-center gap-2 animate-pulse"><Loader2 className="animate-spin"/> Analyse en cours...</div>}
        {result && (
          <div className="mt-6 bg-green-50 border border-green-200 rounded-xl p-6">
            <div className="flex items-center gap-2 text-green-700 mb-4 font-bold"><CheckCircle/> Document traité !</div>
            <div className="grid grid-cols-3 gap-4 font-medium">
               <div className="bg-white p-3 rounded shadow-sm border border-green-100"><div className="text-xs text-slate-400">CLIENT</div>{result.client_name || "N/A"}</div>
               <div className="bg-white p-3 rounded shadow-sm border border-green-100"><div className="text-xs text-slate-400">N°</div>{result.invoice_number || "Auto"}</div>
               <div className="bg-white p-3 rounded shadow-sm border border-green-100"><div className="text-xs text-slate-400">TTC</div>{result.total_ttc?.toFixed(2)} €</div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
export default UploadZone;
"""
with open(file_path, "w", encoding="utf-8") as f:
    f.write(content.strip())
print(f"SUCCES : {file_path} a été mis à jour.")
