import os

code = """'use client';

import React, { useState, useRef, useEffect } from 'react';
import { 
    Mic, MicOff, Send, FileText, Sparkles, CheckCircle2, 
    TrendingUp, AlertCircle, RefreshCw, User, Phone, MapPin, Zap
} from 'lucide-react';

const TENANT_ID = '1f6bab05-2753-49da-a452-1c4ee6ea9a88';

export default function UploadZone({ onQuoteCreated }: { onQuoteCreated?: () => void }) {
    const [mode, setMode] = useState<'voice' | 'text'>('text');
    const [textInput, setTextInput] = useState('');
    const [isRecording, setIsRecording] = useState(false);
    const [transcript, setTranscript] = useState('');
    const [processing, setProcessing] = useState(false);
    const [aiResult, setAiResult] = useState<any>(null);
    const [creatingQuote, setCreatingQuote] = useState(false);
    const [successMessage, setSuccessMessage] = useState<string | null>(null);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    const recognitionRef = useRef<any>(null);

    useEffect(() => {
        if (typeof window !== 'undefined') {
            const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
            if (SpeechRecognition) {
                const reco = new SpeechRecognition();
                reco.continuous = true;
                reco.interimResults = true;
                reco.lang = 'fr-FR';

                reco.onresult = (event: any) => {
                    let current = '';
                    for (let i = 0; i < event.results.length; i++) {
                        current += event.results[i][0].transcript + ' ';
                    }
                    setTranscript(current.trim());
                };

                reco.onerror = (e: any) => console.warn('Speech notice:', e.error);
                recognitionRef.current = reco;
            }
        }
    }, []);

    const toggleRecording = () => {
        if (isRecording) {
            if (recognitionRef.current) recognitionRef.current.stop();
            setIsRecording(false);
            if (transcript.trim()) {
                handleProcessText(transcript);
            }
        } else {
            setTranscript('');
            setAiResult(null);
            setSuccessMessage(null);
            setErrorMessage(null);
            if (recognitionRef.current) {
                try {
                    recognitionRef.current.start();
                    setIsRecording(true);
                } catch (e) {
                    setIsRecording(true);
                }
            } else {
                setErrorMessage("La dictée vocale directe nécessite Google Chrome ou Microsoft Edge.");
            }
        }
    };

    const handleProcessText = async (textToSend: string) => {
        if (!textToSend.trim()) return;
        setProcessing(true);
        setErrorMessage(null);
        setSuccessMessage(null);

        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/documents/process-text?tenant_id=${TENANT_ID}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ raw_text: textToSend })
            });

            if (!res.ok) throw new Error("Erreur de traitement par l'IA");
            const data = await res.json();
            setAiResult(data);
        } catch (err: any) {
            setErrorMessage(err.message || "Échec de l'analyse.");
        } finally {
            setProcessing(false);
        }
    };

    // Robust extraction of items array
    const resultItems = aiResult ? (aiResult.items || aiResult.extracted_items || []) : [];
    const marginRate = aiResult ? (aiResult.estimated_margin_rate ?? aiResult.global_margin_percent ?? 0) : 0;
    const clientName = aiResult ? (aiResult.client_name || 'Client Particulier') : '';
    const clientAddress = aiResult ? (aiResult.address || aiResult.client_address || '') : '';
    const clientPhone = aiResult ? (aiResult.client_phone || '') : '';

    const handleCreateQuoteFromAI = async () => {
        if (!resultItems || resultItems.length === 0) {
            setErrorMessage("Aucune prestation détectée à inclure dans le devis.");
            return;
        }

        setCreatingQuote(true);
        setErrorMessage(null);

        try {
            const payload = {
                client_name: clientName,
                client_phone: clientPhone,
                address: clientAddress,
                items: resultItems.map((it: any) => ({
                    reference: it.reference || '',
                    title: it.title,
                    description: it.description || '',
                    quantity: Number(it.quantity) || 1.0,
                    unit: it.unit || 'u',
                    unit_price_ht: Number(it.unit_price_ht) || 0.0,
                    cost_ht: Number(it.cost_ht) || 0.0,
                    vat_rate: Number(it.vat_rate) || 10.0,
                    total_ht: Number(it.line_total_ht ?? it.total_ht) || (Number(it.quantity || 1) * Number(it.unit_price_ht || 0))
                })),
                total_ht: Number(aiResult.total_ht),
                total_tva: Number(aiResult.total_tva),
                total_ttc: Number(aiResult.total_ttc)
            };

            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/?tenant_id=${TENANT_ID}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || "Erreur de création du devis.");
            }

            const created = await res.json();
            setSuccessMessage(`🎉 Devis ${created.quote_number} créé avec succès (${created.total_ttc?.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} € TTC) !`);
            setAiResult(null);
            setTextInput('');
            setTranscript('');

            if (onQuoteCreated) {
                onQuoteCreated();
            }
        } catch (err: any) {
            setErrorMessage(err.message || "Erreur lors de l'enregistrement du devis.");
        } finally {
            setCreatingQuote(false);
        }
    };

    return (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl relative overflow-hidden">
            {/* Header */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
                <div>
                    <div className="flex items-center gap-2">
                        <span className="p-2 bg-blue-500/20 text-blue-400 rounded-xl">
                            <Sparkles className="w-5 h-5" />
                        </span>
                        <h2 className="text-xl font-bold text-white tracking-tight">Assistant Devis Vocal & Notes</h2>
                    </div>
                    <p className="text-sm text-slate-400 mt-1">Dictez ou écrivez vos notes de chantier, l'IA chiffre le devis avec votre catalogue.</p>
                </div>

                <div className="flex bg-slate-800/80 p-1 rounded-xl border border-slate-700/60">
                    <button
                        onClick={() => setMode('voice')}
                        className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
                            mode === 'voice' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'
                        }`}
                    >
                        <Mic className="w-4 h-4" /> Dictée Vocale
                    </button>
                    <button
                        onClick={() => setMode('text')}
                        className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
                            mode === 'text' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-white'
                        }`}
                    >
                        <FileText className="w-4 h-4" /> Saisie Texte
                    </button>
                </div>
            </div>

            {/* Input Zone */}
            {mode === 'voice' ? (
                <div className="flex flex-col items-center justify-center p-8 bg-slate-800/40 border-2 border-dashed border-slate-700 rounded-2xl text-center">
                    <button
                        onClick={toggleRecording}
                        className={`w-20 h-20 rounded-full flex items-center justify-center transition-all shadow-2xl ${
                            isRecording ? 'bg-red-500 text-white shadow-red-500/50 animate-pulse' : 'bg-blue-600 text-white shadow-blue-500/40'
                        }`}
                    >
                        {isRecording ? <MicOff className="w-8 h-8" /> : <Mic className="w-8 h-8" />}
                    </button>

                    <div className="mt-4">
                        <p className="text-base font-medium text-white">
                            {isRecording ? '🎙️ Écoute en direct... Parlez !' : 'Cliquez sur le micro pour parler'}
                        </p>
                        <p className="text-xs text-slate-400 mt-1">
                            Ex: &quot;Devis pour Sophie Martin au 14 rue de la Pompe, remplacement chauffe-eau 200L avec groupe de sécurité et 2h de main d'oeuvre&quot;
                        </p>
                    </div>

                    {transcript && (
                        <div className="w-full mt-6 p-4 bg-slate-800 border border-slate-700 rounded-xl text-left">
                            <span className="text-xs font-semibold text-blue-400 flex items-center gap-1.5 mb-1">
                                <Sparkles className="w-3.5 h-3.5" /> Transcription en direct :
                            </span>
                            <p className="text-sm text-slate-200 italic">&ldquo;{transcript}&rdquo;</p>
                            {isRecording && (
                                <button
                                    onClick={toggleRecording}
                                    className="mt-3 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-semibold flex items-center gap-2"
                                >
                                    <Send className="w-3.5 h-3.5" /> Terminer et Analyser
                                </button>
                            )}
                        </div>
                    )}
                </div>
            ) : (
                <div className="space-y-3">
                    <textarea
                        value={textInput}
                        onChange={(e) => setTextInput(e.target.value)}
                        placeholder="Ex: Remplacement chauffe-eau 200L Atlantic chez Sophie Martin 14 rue de la Pompe avec groupe de sécurité et 2 heures de main d'oeuvre"
                        rows={4}
                        className="w-full bg-slate-800/50 border border-slate-700 rounded-xl p-4 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
                    />
                    <div className="flex justify-end">
                        <button
                            onClick={() => handleProcessText(textInput)}
                            disabled={processing || !textInput.trim()}
                            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-800 text-white text-xs font-semibold rounded-xl flex items-center gap-2 shadow-lg shadow-blue-500/20"
                        >
                            {processing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                            {processing ? "Analyse en cours..." : "Analyser et Chiffrer"}
                        </button>
                    </div>
                </div>
            )}

            {/* Error & Success alerts */}
            {errorMessage && (
                <div className="mt-4 p-4 bg-red-500/10 border border-red-500/30 rounded-xl flex items-center gap-3 text-red-400 text-sm">
                    <AlertCircle className="w-5 h-5 flex-shrink-0" />
                    <span>{errorMessage}</span>
                </div>
            )}

            {successMessage && (
                <div className="mt-4 p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center gap-3 text-emerald-400 text-sm">
                    <CheckCircle2 className="w-5 h-5 flex-shrink-0" />
                    <span>{successMessage}</span>
                </div>
            )}

            {/* AI Result Card */}
            {aiResult && (
                <div className="mt-6 p-5 bg-slate-800/90 border border-blue-500/40 rounded-2xl shadow-xl">
                    <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 pb-4 border-b border-slate-700">
                        <div>
                            <div className="flex items-center gap-2">
                                <Zap className="w-4 h-4 text-amber-400" />
                                <h3 className="font-bold text-white text-base">Proposition de Devis</h3>
                            </div>
                            <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300 mt-1">
                                {clientName && (
                                    <span className="flex items-center gap-1">
                                        <User className="w-3.5 h-3.5 text-blue-400" />
                                        <strong>{clientName}</strong>
                                    </span>
                                )}
                                {clientPhone && (
                                    <span className="flex items-center gap-1">
                                        <Phone className="w-3.5 h-3.5 text-emerald-400" />
                                        {clientPhone}
                                    </span>
                                )}
                                {clientAddress && (
                                    <span className="flex items-center gap-1">
                                        <MapPin className="w-3.5 h-3.5 text-amber-400" />
                                        {clientAddress}
                                    </span>
                                )}
                            </div>
                        </div>

                        {marginRate > 0 && (
                            <div className="px-3 py-1.5 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center gap-2">
                                <TrendingUp className="w-4 h-4 text-emerald-400" />
                                <span className="text-xs text-emerald-300 font-semibold">
                                    Marge estimée : {marginRate}%
                                </span>
                            </div>
                        )}
                    </div>

                    {/* Prestations Table */}
                    <div className="mt-4 overflow-x-auto">
                        <table className="w-full text-left text-xs">
                            <thead>
                                <tr className="text-slate-400 border-b border-slate-700/60 pb-2">
                                    <th className="py-2">Prestation / Fourniture</th>
                                    <th className="py-2 text-center">Qté</th>
                                    <th className="py-2 text-right">P.U HT</th>
                                    <th className="py-2 text-center">TVA</th>
                                    <th className="py-2 text-right">Total HT</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800">
                                {resultItems.map((item: any, idx: number) => {
                                    const unitPrice = Number(item.unit_price_ht) || 0;
                                    const qty = Number(item.quantity) || 1;
                                    const totalLine = Number(item.line_total_ht ?? item.total_ht) || (qty * unitPrice);
                                    return (
                                        <tr key={idx} className="hover:bg-slate-700/30">
                                            <td className="py-2.5 pr-2">
                                                <p className="font-semibold text-slate-200">{item.title}</p>
                                                {item.description && <p className="text-[11px] text-slate-400">{item.description}</p>}
                                            </td>
                                            <td className="py-2.5 text-center text-slate-300 font-medium">
                                                {qty} {item.unit || 'u'}
                                            </td>
                                            <td className="py-2.5 text-right text-slate-300 font-mono">
                                                {unitPrice.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                                            </td>
                                            <td className="py-2.5 text-center text-slate-400">
                                                {item.vat_rate || 10}%
                                            </td>
                                            <td className="py-2.5 text-right font-semibold text-white font-mono">
                                                {totalLine.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>

                    {/* Totals & Submit */}
                    <div className="mt-4 pt-4 border-t border-slate-700 flex flex-col sm:flex-row justify-between items-end sm:items-center gap-4">
                        <div className="text-xs space-y-1">
                            <div className="flex gap-4 text-slate-400">
                                <span>Total HT : <strong className="text-slate-200 font-mono">{Number(aiResult.total_ht || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €</strong></span>
                                <span>TVA : <strong className="text-slate-200 font-mono">{Number(aiResult.total_tva || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €</strong></span>
                            </div>
                            <div className="text-base font-bold text-white">
                                Total TTC : <span className="text-blue-400 font-mono">{Number(aiResult.total_ttc || 0).toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €</span>
                            </div>
                        </div>

                        <button
                            onClick={handleCreateQuoteFromAI}
                            disabled={creatingQuote}
                            className="w-full sm:w-auto px-6 py-3 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-xs rounded-xl shadow-lg shadow-emerald-600/30 flex items-center justify-center gap-2 transition-all transform hover:scale-102"
                        >
                            {creatingQuote ? (
                                <>
                                    <RefreshCw className="w-4 h-4 animate-spin" />
                                    Création du devis...
                                </>
                            ) : (
                                <>
                                    <CheckCircle2 className="w-4 h-4" />
                                    Valider & Créer le Devis
                                </>
                            )}
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
"""

with open(os.path.join("..", "frontend", "src", "components", "UploadZone.tsx"), "w", encoding="utf-8") as f:
    f.write(code)

print("✅ UploadZone.tsx mis à jour avec la confirmation des clés du backend !")
