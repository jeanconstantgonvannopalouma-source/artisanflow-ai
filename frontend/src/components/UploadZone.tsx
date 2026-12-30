'use client';

import React, { useState, useRef, useEffect } from 'react';
import {
    Mic, MicOff, Send, Sparkles, CheckCircle2,
    TrendingUp, AlertCircle, RefreshCw, User, Phone, MapPin,
    Zap, FileCheck, Edit3, Volume2, UploadCloud, Camera,
    FileText, Image as ImageIcon, X, Keyboard
} from 'lucide-react';
import axios from 'axios';
import { API_BASE } from '@/services/api';

const TENANT_ID = '1f6bab05-2753-49da-a452-1c4ee6ea9a88';

// Encodeur PCM WAV 16-bit universel
function encodeWAV(samples: Float32Array, sampleRate: number): Blob {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);

    const writeString = (offset: number, string: string) => {
        for (let i = 0; i < string.length; i++) {
            view.setUint8(offset + i, string.charCodeAt(i));
        }
    };

    writeString(0, 'RIFF');
    view.setUint32(4, 36 + samples.length * 2, true);
    writeString(8, 'WAVE');
    writeString(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, 1, true); // Mono
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true); // 16-bit
    writeString(36, 'data');
    view.setUint32(40, samples.length * 2, true);

    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }

    return new Blob([buffer], { type: 'audio/wav' });
}

export default function UploadZone({
    tenantId = "1f6bab05-2753-49da-a452-1c4ee6ea9a88",
    onQuoteCreated,
    onProcessed
}: {
    tenantId?: string;
    onQuoteCreated?: () => void;
    onProcessed?: () => void;
} = {}) {
    const [mode, setMode] = useState<'voice' | 'file' | 'camera' | 'text'>('voice');
    const [liveText, setLiveText] = useState('');
    const [isRecording, setIsRecording] = useState(false);
    const [recordTime, setRecordTime] = useState(0);
    const [audioLevel, setAudioLevel] = useState(0);
    const [processing, setProcessing] = useState(false);
    const [aiResult, setAiResult] = useState<any>(null);
    const [creatingQuote, setCreatingQuote] = useState(false);
    const [successMessage, setSuccessMessage] = useState<string | null>(null);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    // États pour fichiers et photos
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [filePreview, setFilePreview] = useState<string | null>(null);
    const [isDragOver, setIsDragOver] = useState(false);
    const fileInputRef = useRef<HTMLInputElement | null>(null);
    const cameraInputRef = useRef<HTMLInputElement | null>(null);

    const audioCtxRef = useRef<AudioContext | null>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const processorRef = useRef<ScriptProcessorNode | null>(null);
    const audioDataRef = useRef<Float32Array[]>([]);
    const timerRef = useRef<any>(null);

    // Timer chrono
    useEffect(() => {
        if (isRecording) {
            setRecordTime(0);
            timerRef.current = setInterval(() => setRecordTime((prev) => prev + 1), 1000);
        } else {
            if (timerRef.current) clearInterval(timerRef.current);
        }
        return () => { if (timerRef.current) clearInterval(timerRef.current); };
    }, [isRecording]);

    const formatTimer = (seconds: number) => {
        const m = Math.floor(seconds / 60).toString().padStart(2, '0');
        const s = (seconds % 60).toString().padStart(2, '0');
        return `${m}:${s}`;
    };

    // Démarrage de l'enregistrement micro
    const startRecording = async () => {
        setErrorMessage(null);
        setSuccessMessage(null);
        audioDataRef.current = [];

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            streamRef.current = stream;

            const audioCtx = new (window.AudioContext || (window as any).webkitAudioContext)({ sampleRate: 16000 });
            audioCtxRef.current = audioCtx;

            const source = audioCtx.createMediaStreamSource(stream);
            const processor = audioCtx.createScriptProcessor(4096, 1, 1);
            processorRef.current = processor;

            processor.onaudioprocess = (e) => {
                const inputData = e.inputBuffer.getChannelData(0);
                audioDataRef.current.push(new Float32Array(inputData));

                let sum = 0;
                for (let i = 0; i < inputData.length; i++) {
                    sum += inputData[i] * inputData[i];
                }
                const rms = Math.sqrt(sum / inputData.length);
                setAudioLevel(Math.min(100, Math.round(rms * 400)));
            };

            source.connect(processor);
            processor.connect(audioCtx.destination);

            setIsRecording(true);
        } catch (err: any) {
            console.error("Erreur micro:", err);
            setErrorMessage("Impossible d'accéder au micro : vérifiez les autorisations de votre navigateur ou utilisez la saisie manuelle.");
        }
    };

    // Arrêt et envoi du WAV
    const stopRecording = async () => {
        setIsRecording(false);
        setAudioLevel(0);

        if (processorRef.current) {
            processorRef.current.disconnect();
            processorRef.current = null;
        }
        if (streamRef.current) {
            streamRef.current.getTracks().forEach((t) => t.stop());
            streamRef.current = null;
        }
        const sampleRate = audioCtxRef.current?.sampleRate || 16000;
        if (audioCtxRef.current) {
            try { await audioCtxRef.current.close(); } catch (e) {}
        }

        const totalLength = audioDataRef.current.reduce((acc, b) => acc + b.length, 0);
        if (totalLength < 8000) {
            setErrorMessage("Enregistrement trop court. Parlez pendant au moins 2 secondes ou utilisez la saisie manuelle.");
            return;
        }

        const mergedSamples = new Float32Array(totalLength);
        let offset = 0;
        for (const buffer of audioDataRef.current) {
            mergedSamples.set(buffer, offset);
            offset += buffer.length;
        }

        const wavBlob = encodeWAV(mergedSamples, sampleRate);
        await sendAudioToBackend(wavBlob);
    };

    const toggleRecording = () => {
        if (isRecording) {
            stopRecording();
        } else {
            startRecording();
        }
    };

    const sendAudioToBackend = async (blob: Blob) => {
        setProcessing(true);
        setErrorMessage(null);

        const formData = new FormData();
        formData.append('file', blob, 'chantier.wav');

        try {
            const res = await axios.post(`${API_BASE}/documents/process-audio?tenant_id=${tenantId || TENANT_ID}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            const data = res.data;
            setAiResult(data);
            if (data.transcribed_text) {
                setLiveText(data.transcribed_text);
            }
        } catch (err: any) {
            console.error("Erreur audio backend:", err);
            setErrorMessage(err.response?.data?.detail || "Aucune parole BTP détectée. Vous pouvez dicter à nouveau ou passer à la saisie manuelle.");
        } finally {
            setProcessing(false);
        }
    };

    // Gestion de l'upload de fichier ou photo
    const handleFileSelected = (file: File) => {
        setSelectedFile(file);
        setErrorMessage(null);
        setSuccessMessage(null);

        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                setFilePreview(e.target?.result as string);
            };
            reader.readAsDataURL(file);
        } else {
            setFilePreview(null);
        }
    };

    const handleUploadFile = async () => {
        if (!selectedFile) return;
        setProcessing(true);
        setErrorMessage(null);
        setSuccessMessage(null);

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const res = await axios.post(`${API_BASE}/documents/process-file?tenant_id=${tenantId || TENANT_ID}`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });

            const data = res.data;
            setAiResult(data);
            if (data.extracted_text) {
                setLiveText(data.extracted_text);
            }
            setSuccessMessage(`Document "${selectedFile.name}" analysé avec succès !`);
        } catch (err: any) {
            console.error("Erreur upload document:", err);
            setErrorMessage(err.response?.data?.detail || "Échec de l'extraction du document. Vérifiez la lisibilité du fichier ou saisissez vos notes au clavier.");
        } finally {
            setProcessing(false);
        }
    };

    const handleProcessText = async (textToSend: string) => {
        if (!textToSend.trim()) return;
        setProcessing(true);
        setErrorMessage(null);

        try {
            const res = await axios.post(`${API_BASE}/documents/process-text?tenant_id=${tenantId || TENANT_ID}`, {
                raw_text: textToSend
            });
            setAiResult(res.data);
        } catch (err: any) {
            setErrorMessage(err.response?.data?.detail || "Échec de l'analyse.");
        } finally {
            setProcessing(false);
        }
    };

    const handleCreateQuote = async () => {
        if (!aiResult) return;
        setCreatingQuote(true);
        setErrorMessage(null);

        try {
            const items = (aiResult.items || aiResult.detected_items || []).map((it: any) => ({
                reference: it.reference || "DIVERS",
                title: it.title || "Prestation",
                description: it.description || "",
                quantity: parseFloat(it.quantity) || 1.0,
                unit: it.unit || "u",
                unit_price_ht: parseFloat(it.unit_price_ht) || 0.0,
                cost_ht: parseFloat(it.cost_ht) || 0.0,
                vat_rate: parseFloat(it.vat_rate) || 10.0,
                total_ht: parseFloat(it.line_total_ht || it.total_ht) || (parseFloat(it.quantity || 1) * parseFloat(it.unit_price_ht || 0))
            }));

            const payload = {
                client_name: aiResult.client_name || "Client Particulier",
                client_address: aiResult.address || aiResult.client_address || "",
                client_phone: aiResult.client_phone || "",
                items: items
            };

            await axios.post(`${API_BASE}/quotes/?tenant_id=${tenantId || TENANT_ID}`, payload);
            setSuccessMessage(`✅ Devis officiel créé avec succès pour ${payload.client_name} !`);
            setAiResult(null);
            setLiveText('');
            setSelectedFile(null);
            setFilePreview(null);
            if (onQuoteCreated) onQuoteCreated();
            if (onProcessed) onProcessed();
            window.dispatchEvent(new Event('refreshDashboard'));
        } catch (err: any) {
            setErrorMessage(err.response?.data?.detail || "Erreur lors de la création du devis.");
        } finally {
            setCreatingQuote(false);
        }
    };

    const resultItems = aiResult ? (aiResult.items || aiResult.detected_items || []) : [];
    const totalHT = resultItems.reduce((acc: number, item: any) => acc + (parseFloat(item.line_total_ht || item.total_ht) || (parseFloat(item.quantity || 1) * parseFloat(item.unit_price_ht || 0))), 0);
    const totalCost = resultItems.reduce((acc: number, item: any) => acc + (parseFloat(item.cost_ht || 0) * parseFloat(item.quantity || 1)), 0);
    const totalTTC = resultItems.reduce((acc: number, item: any) => {
        const lineHt = parseFloat(item.line_total_ht || item.total_ht) || (parseFloat(item.quantity || 1) * parseFloat(item.unit_price_ht || 0));
        const vat = parseFloat(item.vat_rate || 10.0);
        return acc + (lineHt * (1 + vat / 100.0));
    }, 0);
    const estimatedMargin = totalHT > 0 ? Math.round(((totalHT - totalCost) / totalHT) * 100) : 35;

    return (
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 mb-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-slate-100">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-blue-600/10 text-blue-600 flex items-center justify-center font-bold">
                        <Sparkles size={20} />
                    </div>
                    <div>
                        <h2 className="text-base font-bold text-slate-900">Ingestion BTP & Générateur IA de Devis</h2>
                        <p className="text-xs text-slate-500">Dictée vocale, PDF fournisseur, scans papier ou saisie manuelle</p>
                    </div>
                </div>

                <div className="flex flex-wrap items-center bg-slate-100 p-1 rounded-xl gap-1">
                    <button
                        onClick={() => { setMode('voice'); setErrorMessage(null); }}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                            mode === 'voice' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                        }`}
                    >
                        <Mic size={14} /> Micro
                    </button>
                    <button
                        onClick={() => { setMode('file'); setErrorMessage(null); }}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                            mode === 'file' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                        }`}
                    >
                        <UploadCloud size={14} /> Fichier / PDF
                    </button>
                    <button
                        onClick={() => { setMode('camera'); setErrorMessage(null); }}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                            mode === 'camera' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                        }`}
                    >
                        <Camera size={14} /> Photo Chantier
                    </button>
                    <button
                        onClick={() => { setMode('text'); setErrorMessage(null); }}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                            mode === 'text' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                        }`}
                    >
                        <Keyboard size={14} /> Saisie Manuelle
                    </button>
                </div>
            </div>

            {successMessage && (
                <div className="mt-4 p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl flex items-center justify-between gap-2 text-sm font-semibold">
                    <div className="flex items-center gap-2">
                        <CheckCircle2 size={18} className="text-emerald-600 shrink-0" />
                        <span>{successMessage}</span>
                    </div>
                    <button onClick={() => setSuccessMessage(null)} className="text-emerald-600 hover:text-emerald-800 p-1 rounded-lg">
                        <X size={16} />
                    </button>
                </div>
            )}

            {errorMessage && (
                <div className="mt-4 p-3.5 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-sm">
                    <div className="flex items-center gap-2 font-semibold">
                        <AlertCircle size={18} className="text-rose-600 shrink-0" />
                        <span>{errorMessage}</span>
                    </div>
                    {mode !== 'text' && (
                        <button
                            onClick={() => {
                                setMode('text');
                                setErrorMessage(null);
                            }}
                            className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 bg-white border border-rose-300 hover:bg-rose-100/70 text-rose-900 text-xs font-bold rounded-lg transition shrink-0"
                        >
                            <Keyboard size={14} />
                            <span>Passer à la saisie manuelle</span>
                        </button>
                    )}
                </div>
            )}

            {/* MODE MICRO / VOIX */}
            {mode === 'voice' && (
                <div className="mt-6 space-y-4">
                    <div className="flex flex-col items-center justify-center py-8 px-4 bg-slate-50/70 rounded-2xl border-2 border-dashed border-slate-200">
                        <div className="relative mb-3">
                            {isRecording && (
                                <div
                                    className="absolute inset-0 rounded-full bg-rose-500/30 transition-all duration-75"
                                    style={{ transform: `scale(${1 + (audioLevel / 100) * 0.9})` }}
                                ></div>
                            )}
                            <button
                                onClick={toggleRecording}
                                className={`relative w-20 h-20 rounded-full flex items-center justify-center shadow-lg transition-all duration-200 ${
                                    isRecording
                                        ? 'bg-rose-600 hover:bg-rose-700 text-white ring-4 ring-rose-200'
                                        : 'bg-blue-600 hover:bg-blue-700 text-white hover:scale-105'
                                }`}
                                title={isRecording ? "Arrêter et envoyer" : "Enregistrer la note vocale"}
                            >
                                {isRecording ? <MicOff size={32} /> : <Mic size={32} />}
                            </button>
                        </div>

                        <div className="text-center space-y-1">
                            {isRecording ? (
                                <div className="space-y-1.5">
                                    <div className="flex items-center justify-center gap-2">
                                        <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse"></span>
                                        <span className="text-sm font-mono font-bold text-rose-600">{formatTimer(recordTime)}</span>
                                        <span className="text-xs font-semibold text-rose-700">• Enregistrement vocal actif</span>
                                    </div>
                                    <div className="text-[11px] text-slate-500 flex items-center justify-center gap-1">
                                        <Volume2 size={13} className="text-rose-500" />
                                        <span>Niveau sonore : <strong>{audioLevel}%</strong></span>
                                    </div>
                                    <p className="text-xs text-slate-400">Recliquez pour arrêter et lancer l'analyse</p>
                                </div>
                            ) : (
                                <div>
                                    <p className="text-sm font-bold text-slate-800">Cliquez pour dicter votre devis</p>
                                    <p className="text-xs text-slate-500">Ex: "Devis pour M. Dupont, pose chauffe-eau 200L et 3 heures de main d'œuvre."</p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}

            {/* MODE FICHIER / PDF / SCAN */}
            {mode === 'file' && (
                <div className="mt-6 space-y-4">
                    <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,image/*,.png,.jpg,.jpeg,.webp,.heic"
                        onChange={(e) => {
                            if (e.target.files && e.target.files[0]) {
                                handleFileSelected(e.target.files[0]);
                            }
                        }}
                        className="hidden"
                    />

                    <div
                        onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
                        onDragLeave={() => setIsDragOver(false)}
                        onDrop={(e) => {
                            e.preventDefault();
                            setIsDragOver(false);
                            if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                                handleFileSelected(e.dataTransfer.files[0]);
                            }
                        }}
                        onClick={() => fileInputRef.current?.click()}
                        className={`flex flex-col items-center justify-center py-8 px-4 rounded-2xl border-2 border-dashed cursor-pointer transition-all ${
                            isDragOver
                                ? 'bg-blue-50/80 border-blue-500 scale-[0.99]'
                                : 'bg-slate-50/70 border-slate-200 hover:border-blue-400 hover:bg-slate-50'
                        }`}
                    >
                        <div className="w-14 h-14 rounded-2xl bg-blue-100 text-blue-600 flex items-center justify-center mb-3 shadow-inner">
                            <UploadCloud size={28} />
                        </div>
                        <p className="text-sm font-bold text-slate-800">Glissez-déposez votre devis PDF, facture fournisseur ou scan ici</p>
                        <p className="text-xs text-slate-500 mt-1">ou <span className="text-blue-600 font-bold underline">parcourez vos fichiers</span> (PDF, PNG, JPG, WEBP)</p>
                    </div>

                    {selectedFile && (
                        <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between gap-3">
                            <div className="flex items-center gap-3 overflow-hidden">
                                {filePreview ? (
                                    <img src={filePreview} alt="Aperçu" className="w-12 h-12 object-cover rounded-lg border border-slate-200" />
                                ) : (
                                    <div className="w-12 h-12 rounded-lg bg-blue-100 text-blue-700 flex items-center justify-center shrink-0 font-bold">
                                        <FileText size={24} />
                                    </div>
                                )}
                                <div className="truncate">
                                    <div className="text-xs font-bold text-slate-900 truncate">{selectedFile.name}</div>
                                    <div className="text-[11px] text-slate-500">{(selectedFile.size / 1024).toFixed(1)} Ko</div>
                                </div>
                            </div>

                            <div className="flex items-center gap-2">
                                <button
                                    onClick={() => { setSelectedFile(null); setFilePreview(null); }}
                                    className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg transition"
                                >
                                    <X size={16} />
                                </button>
                                <button
                                    onClick={handleUploadFile}
                                    disabled={processing}
                                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition disabled:opacity-50"
                                >
                                    {processing ? <RefreshCw size={14} className="animate-spin" /> : <Sparkles size={14} />}
                                    <span>{processing ? "Extraction..." : "Analyser le document"}</span>
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* MODE PHOTO / CAMÉRA CHANTIER */}
            {mode === 'camera' && (
                <div className="mt-6 space-y-4">
                    <input
                        ref={cameraInputRef}
                        type="file"
                        accept="image/*"
                        capture="environment"
                        onChange={(e) => {
                            if (e.target.files && e.target.files[0]) {
                                handleFileSelected(e.target.files[0]);
                            }
                        }}
                        className="hidden"
                    />

                    <div className="flex flex-col items-center justify-center py-8 px-4 bg-slate-50/70 rounded-2xl border-2 border-dashed border-slate-200">
                        <button
                            onClick={() => cameraInputRef.current?.click()}
                            className="w-16 h-16 rounded-full bg-emerald-600 hover:bg-emerald-700 text-white flex items-center justify-center shadow-lg transition-transform hover:scale-105 mb-3"
                        >
                            <Camera size={28} />
                        </button>
                        <p className="text-sm font-bold text-slate-800">Prenez en photo votre carnet de chantier ou devis papier</p>
                        <p className="text-xs text-slate-500 mt-1">Déclencheur direct appareil photo smartphone & tablette</p>
                    </div>

                    {selectedFile && (
                        <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between gap-3">
                            <div className="flex items-center gap-3 overflow-hidden">
                                {filePreview ? (
                                    <img src={filePreview} alt="Aperçu" className="w-14 h-14 object-cover rounded-lg border border-slate-200" />
                                ) : (
                                    <div className="w-14 h-14 rounded-lg bg-emerald-100 text-emerald-700 flex items-center justify-center shrink-0">
                                        <ImageIcon size={24} />
                                    </div>
                                )}
                                <div className="truncate">
                                    <div className="text-xs font-bold text-slate-900 truncate">{selectedFile.name}</div>
                                    <div className="text-[11px] text-slate-500">Photo prête pour extraction</div>
                                </div>
                            </div>

                            <div className="flex items-center gap-2">
                                <button
                                    onClick={() => { setSelectedFile(null); setFilePreview(null); }}
                                    className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg transition"
                                >
                                    <X size={16} />
                                </button>
                                <button
                                    onClick={handleUploadFile}
                                    disabled={processing}
                                    className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition disabled:opacity-50"
                                >
                                    {processing ? <RefreshCw size={14} className="animate-spin" /> : <Sparkles size={14} />}
                                    <span>{processing ? "Lecture OCR..." : "Extraire les métrés"}</span>
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* MODE CLAVIER / TEXTE */}
            {mode === 'text' && (
                <div className="mt-6 space-y-3">
                    <label className="text-xs font-bold text-slate-700">Saisissez les détails de vos travaux ou collez une note :</label>
                    <textarea
                        value={liveText}
                        onChange={(e) => setLiveText(e.target.value)}
                        placeholder="Ex: Remplacement chauffe-eau 200L chez Dupont Jean au 12 rue de la Paix 75002 Paris, tel 0612345678. Prévoir 3h de main d'œuvre..."
                        className="w-full h-28 p-3.5 text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none text-slate-800"
                    />
                    <div className="flex justify-end">
                        <button
                            onClick={() => handleProcessText(liveText)}
                            disabled={processing || !liveText.trim()}
                            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-2 transition"
                        >
                            {processing ? <RefreshCw size={14} className="animate-spin" /> : <Send size={14} />}
                            <span>{processing ? "Analyse IA..." : "Analyser la note"}</span>
                        </button>
                    </div>
                </div>
            )}

            {/* ZONE TRANSCRIPTION MODIFIABLE */}
            {liveText && mode !== 'text' && (
                <div className="mt-4 bg-slate-50 p-4 rounded-xl border border-slate-200">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-xs font-bold text-slate-700 flex items-center gap-1.5">
                            <Edit3 size={13} className="text-blue-600" />
                            Données détectées :
                        </span>
                        <button
                            onClick={() => handleProcessText(liveText)}
                            disabled={processing}
                            className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-lg shadow-xs flex items-center gap-1.5 transition disabled:opacity-50"
                        >
                            {processing ? <RefreshCw size={12} className="animate-spin" /> : <Sparkles size={12} />}
                            <span>Réanalyser</span>
                        </button>
                    </div>
                    <textarea
                        value={liveText}
                        onChange={(e) => setLiveText(e.target.value)}
                        rows={3}
                        className="w-full p-3 text-sm rounded-lg border border-slate-200 bg-white text-slate-800 resize-none"
                    />
                </div>
            )}

            {/* ÉTAT CHARGEMENT */}
            {processing && (
                <div className="mt-6 p-6 bg-blue-50/50 rounded-2xl border border-blue-100 text-center animate-pulse">
                    <RefreshCw size={24} className="animate-spin mx-auto text-blue-600 mb-2" />
                    <p className="text-sm font-bold text-blue-900">Analyse et extraction des données BTP...</p>
                    <p className="text-xs text-blue-600 mt-0.5">Calcul des heures de pose, fournitures, TVA et marge brute.</p>
                </div>
            )}

            {/* RÉSULTAT ANALYSE & CRÉATION DEVIS */}
            {aiResult && !processing && (
                <div className="mt-6 p-5 bg-slate-50 rounded-2xl border border-slate-200/90 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-4 rounded-xl border border-slate-200/80">
                        <div className="space-y-1">
                            <div className="flex items-center gap-2">
                                <User size={16} className="text-blue-600" />
                                <span className="font-bold text-slate-900 text-sm">
                                    {aiResult.client_name || "Client Particulier"}
                                </span>
                            </div>
                            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
                                {aiResult.address && (
                                    <span className="flex items-center gap-1">
                                        <MapPin size={13} className="text-slate-400" /> {aiResult.address}
                                    </span>
                                )}
                                {aiResult.client_phone && (
                                    <span className="flex items-center gap-1">
                                        <Phone size={13} className="text-slate-400" /> {aiResult.client_phone}
                                    </span>
                                )}
                            </div>
                        </div>

                        <div className="flex items-center gap-2 bg-emerald-50 px-3 py-1.5 rounded-lg border border-emerald-200">
                            <TrendingUp size={16} className="text-emerald-600" />
                            <div className="text-right">
                                <div className="text-[10px] font-bold text-emerald-800 uppercase">Marge Brute</div>
                                <div className="text-xs font-black text-emerald-700">~{estimatedMargin}%</div>
                            </div>
                        </div>
                    </div>

                    <div className="bg-white rounded-xl border border-slate-200/80 overflow-hidden">
                        <table className="w-full text-left text-xs text-slate-700">
                            <thead className="bg-slate-100/70 text-slate-600 font-bold border-b border-slate-200">
                                <tr>
                                    <th className="p-3">Désignation</th>
                                    <th className="p-3 text-center">Qté</th>
                                    <th className="p-3 text-right">P.U HT</th>
                                    <th className="p-3 text-center">TVA</th>
                                    <th className="p-3 text-right">Total HT</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {resultItems.map((item: any, idx: number) => {
                                    const qty = parseFloat(item.quantity) || 1;
                                    const pu = parseFloat(item.unit_price_ht) || 0;
                                    const totalLine = parseFloat(item.line_total_ht || item.total_ht) || (qty * pu);

                                    return (
                                        <tr key={idx} className="hover:bg-slate-50/50">
                                            <td className="p-3">
                                                <div className="font-bold text-slate-900">{item.title}</div>
                                                {item.description && <div className="text-[11px] text-slate-500">{item.description}</div>}
                                            </td>
                                            <td className="p-3 text-center font-mono">{qty} {item.unit || 'u'}</td>
                                            <td className="p-3 text-right font-mono">{pu.toFixed(2)} €</td>
                                            <td className="p-3 text-center font-mono">{item.vat_rate || 10}%</td>
                                            <td className="p-3 text-right font-bold text-slate-900 font-mono">{totalLine.toFixed(2)} €</td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>

                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2">
                        <div className="flex items-center gap-4 text-xs">
                            <span className="text-slate-500">Total HT : <strong className="text-slate-900">{totalHT.toFixed(2)} €</strong></span>
                            <span className="text-slate-500">Total TTC : <strong className="text-blue-700 text-sm">{totalTTC.toFixed(2)} €</strong></span>
                        </div>

                        <button
                            onClick={handleCreateQuote}
                            disabled={creatingQuote}
                            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold rounded-xl shadow-md transition flex items-center justify-center gap-2"
                        >
                            {creatingQuote ? <RefreshCw size={15} className="animate-spin" /> : <FileCheck size={16} />}
                            <span>{creatingQuote ? "Création du devis..." : "⚡ Générer le Devis Officiel"}</span>
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
