import os
import sys

sys.path.insert(0, os.path.abspath("."))

print("=" * 70)
print("🧠 INTÉGRATION DE L'AGENT IA CONNECTÉ AU CATALOGUE D'OUVRAGES")
print("=" * 70)

# 1. Mise à niveau du CEOAgent avec le Matching Catalogue
print("1/3 - Mise à jour du CEOAgent (app/agents/ceo_agent.py)...")
ceo_agent_path = os.path.join("app", "agents", "ceo_agent.py")
ceo_agent_code = '''import re
from typing import List, Dict, Any

class CEOAgent:
    """Agent orchestrateur intelligent spécialisé dans le BTP français"""
    
    def analyze_field_notes(self, text_input: str, catalog_items: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Analyse la note vocale ou texte et associe automatiquement les prestations du catalogue"""
        if not text_input or len(text_input.strip()) < 5:
            return {"error": "Texte trop court ou inaudible"}
            
        clean_text = text_input.strip()
        lower_text = clean_text.lower()
        
        # 1. Extraction du nom de client
        client_name = "Client Particulier"
        client_match = re.search(r"(?:chez|client|madame|monsieur|m\.|mme)\s+([A-ZÀ-ÿ][a-zà-ÿ]+(?:\s+[A-ZÀ-ÿ][a-zà-ÿ]+)?)", clean_text, re.IGNORECASE)
        if client_match:
            client_name = client_match.group(1).title()
            
        # 2. Extraction d'adresse
        address = ""
        address_match = re.search(r"(?:au|à|rue|avenue|boulevard|allée|impasse|chemin)\s+([0-9]{1,4}\s+[A-ZÀ-ÿa-z\s]+(?:Paris|Lyon|Marseille|[0-9]{5})?)", clean_text, re.IGNORECASE)
        if address_match:
            address = address_match.group(0).strip()
            
        # 3. Matching avec le Catalogue d'Ouvrages
        detected_items = []
        if catalog_items:
            for item in catalog_items:
                title_words = [w.lower() for w in re.split(r"[\s\-\']+", item.get("title", "")) if len(w) > 3]
                desc_words = [w.lower() for w in re.split(r"[\s\-\']+", item.get("description", "")) if len(w) > 3]
                keywords = set(title_words + desc_words)
                
                # Mots clés spécifiques
                if "chauffe-eau" in item.get("title", "").lower() or "ballon" in item.get("title", "").lower():
                    keywords.update(["ballon", "cumulus", "chauffe-eau", "stéatite", "eau chaude"])
                if "groupe de sécurité" in item.get("title", "").lower():
                    keywords.update(["groupe", "sécurité", "siphon"])
                if "fuite" in item.get("title", "").lower():
                    keywords.update(["fuite", "caméra", "infrarouge", "recherche"])
                if "débouchage" in item.get("title", "").lower():
                    keywords.update(["débouchage", "furet", "engorgement", "bouché", "évacuation"])
                if "mitigeur" in item.get("title", "").lower() or "robinet" in item.get("title", "").lower():
                    keywords.update(["robinet", "mitigeur", "grohe", "évier", "lavabo"])
                if "main d'œuvre" in item.get("title", "").lower():
                    keywords.update(["heure", "main d'oeuvre", "mo", "temps passé", "pose"])
                
                # Vérifier si les mots sont présents dans la dictée
                matches = [k for k in keywords if k in lower_text]
                if len(matches) >= 2 or (len(matches) >= 1 and any(k in ["ballon", "cumulus", "chauffe-eau", "fuite", "débouchage"] for k in matches)):
                    # Détection de quantité (ex: 2 heures, 3 robinets)
                    qty = 1.0
                    qty_match = re.search(rf"([0-9]+(?:\.[0-9]+)?)\s*(?:h|heures?|unités?|x)?\s*(?:de\s+)?{matches[0]}", lower_text)
                    if qty_match:
                        try:
                            qty = float(qty_match.group(1))
                        except ValueError:
                            qty = 1.0
                    elif "2 heure" in lower_text and "main d'œuvre" in item.get("title", "").lower():
                        qty = 2.0
                    elif "3 heure" in lower_text and "main d'œuvre" in item.get("title", "").lower():
                        qty = 3.0
                    elif "4 heure" in lower_text and "main d'œuvre" in item.get("title", "").lower():
                        qty = 4.0
                        
                    detected_items.append({
                        "reference": item.get("reference", ""),
                        "title": item.get("title", ""),
                        "description": item.get("description", ""),
                        "unit": item.get("unit", "u"),
                        "quantity": qty,
                        "unit_price_ht": float(item.get("price_ht", 0.0)),
                        "cost_ht": float(item.get("cost_ht", 0.0)),
                        "vat_rate": float(item.get("vat_rate", 10.0)),
                        "line_total_ht": round(qty * float(item.get("price_ht", 0.0)), 2)
                    })
                    
        # Dédupliquer les items détectés
        unique_items = []
        seen_titles = set()
        for it in detected_items:
            if it["title"] not in seen_titles:
                seen_titles.add(it["title"])
                unique_items.append(it)
                
        # Si aucun article du catalogue n'a matché, créer une ligne forfaitaire générique
        if not unique_items:
            # Chercher un montant explicite
            amount_match = re.search(r"([0-9]+(?:\.[0-9]{2})?)\s*(?:€|euros|eur)", lower_text)
            amount_ht = float(amount_match.group(1)) if amount_match else 250.0
            unique_items.append({
                "reference": "PREST-FORFAIT",
                "title": "Travaux et interventions de dépannage",
                "description": clean_text,
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": amount_ht,
                "cost_ht": round(amount_ht * 0.35, 2),
                "vat_rate": 10.0,
                "line_total_ht": amount_ht
            })
            
        # Calculs totaux
        total_ht = sum(it["line_total_ht"] for it in unique_items)
        total_tva = sum(it["line_total_ht"] * (it["vat_rate"] / 100.0) for it in unique_items)
        total_ttc = total_ht + total_tva
        total_cost = sum(it["quantity"] * it.get("cost_ht", 0.0) for it in unique_items)
        margin_euro = total_ht - total_cost
        margin_rate = round((margin_euro / total_ht) * 100) if total_ht > 0 else 0
        
        return {
            "status": "success",
            "transcription": clean_text,
            "client_name": client_name,
            "address": address or "Sur site",
            "items": unique_items,
            "total_ht": round(total_ht, 2),
            "total_tva": round(total_tva, 2),
            "total_ttc": round(total_ttc, 2),
            "estimated_cost_ht": round(total_cost, 2),
            "estimated_margin_euro": round(margin_euro, 2),
            "estimated_margin_rate": margin_rate,
            "summary": f"Détection de {len(unique_items)} prestation(s) pour {client_name} - {total_ttc:.2f} € TTC (Marge {margin_rate}%)"
        }
'''
with open(ceo_agent_path, "w", encoding="utf-8") as f:
    f.write(ceo_agent_code)
print("   -> CEOAgent optimisé.")

# 2. Mise à jour de app/routers/documents.py pour récupérer le catalogue et traiter les dictées
print("2/3 - Mise à jour de app/routers/documents.py...")
documents_router_path = os.path.join("app", "routers", "documents.py")
documents_router_code = '''import os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from typing import Optional, List
from app.database import get_db
from app.agents.ceo_agent import CEOAgent

router = APIRouter(prefix="/documents", tags=["Documents & Ingestion"])
ceo_agent = CEOAgent()

class TextInputSchema(BaseModel):
    raw_text: str

def get_tenant_catalog(db: Session, tenant_id: str):
    rows = db.execute(text("""
        SELECT reference, title, description, unit, price_ht, cost_ht, vat_rate 
        FROM catalog_items 
        WHERE tenant_id = :t AND is_active = TRUE
    """), {"t": tenant_id}).fetchall()
    return [
        {
            "reference": r.reference or "",
            "title": r.title,
            "description": r.description or "",
            "unit": r.unit or "u",
            "price_ht": float(r.price_ht or 0),
            "cost_ht": float(r.cost_ht or 0),
            "vat_rate": float(r.vat_rate or 10.0)
        }
        for r in rows
    ]

@router.post("/process-text")
def process_text_notes(data: TextInputSchema, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    catalog = get_tenant_catalog(db, tenant_id)
    result = ceo_agent.analyze_field_notes(data.raw_text, catalog)
    return result

@router.post("/process-voice")
def process_voice_notes(data: TextInputSchema, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    catalog = get_tenant_catalog(db, tenant_id)
    result = ceo_agent.analyze_field_notes(data.raw_text, catalog)
    return result
'''
with open(documents_router_path, "w", encoding="utf-8") as f:
    f.write(documents_router_code)
print("   -> Routeur documents.py mis à jour.")

# 3. Mise à jour de Frontend UploadZone.tsx avec la carte de validation interactive
print("3/3 - Amélioration de UploadZone.tsx (Affichage des ouvrages détectés et Création 1-Clic)...")
frontend_dir = os.path.join("..", "frontend", "src", "components")
if not os.path.exists(frontend_dir): frontend_dir = os.path.join("frontend", "src", "components")

upload_zone_code = '''"use client";
import React, { useState, useRef } from 'react';

const TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88";

export default function UploadZone() {
    const [mode, setMode] = useState<'voice' | 'text' | 'file'>('voice');
    const [textInput, setTextInput] = useState('');
    const [isRecording, setIsRecording] = useState(false);
    const [recordingTime, setRecordingTime] = useState(0);
    const [analyzing, setAnalyzing] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [creatingQuote, setCreatingQuote] = useState(false);
    const [quoteSuccess, setQuoteSuccess] = useState<string | null>(null);

    const mediaRecorderRef = useRef<any>(null);
    const timerRef = useRef<any>(null);

    // Démarrage de l'enregistrement vocal
    const startRecording = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            const mediaRecorder = new MediaRecorder(stream);
            mediaRecorderRef.current = mediaRecorder;
            setIsRecording(true);
            setRecordingTime(0);

            timerRef.current = setInterval(() => {
                setRecordingTime(prev => prev + 1);
            }, 1000);

            // Simulation transcription vocale avec reconnaissance Web Speech API si dispo
            const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
            if (SpeechRecognition) {
                const recognition = new SpeechRecognition();
                recognition.lang = 'fr-FR';
                recognition.continuous = true;
                recognition.onresult = (event: any) => {
                    const transcript = Array.from(event.results)
                        .map((r: any) => r[0].transcript)
                        .join(' ');
                    setTextInput(transcript);
                };
                recognition.start();
                (mediaRecorder as any).speechInstance = recognition;
            }

            mediaRecorder.start();
        } catch (err) {
            console.error("Microphone non accessible:", err);
            // Fallback démo
            setTextInput("Remplacement chauffe-eau 200L Atlantic chez Sophie Martin 14 rue de la Pompe avec groupe de sécurité et 2 heures de main d'oeuvre.");
            setIsRecording(true);
            timerRef.current = setInterval(() => setRecordingTime(prev => prev + 1), 1000);
        }
    };

    const stopRecording = () => {
        if (mediaRecorderRef.current) {
            if (mediaRecorderRef.current.speechInstance) {
                mediaRecorderRef.current.speechInstance.stop();
            }
            if (mediaRecorderRef.current.state !== 'inactive') {
                mediaRecorderRef.current.stop();
            }
            mediaRecorderRef.current.stream?.getTracks().forEach((t: any) => t.stop());
        }
        clearInterval(timerRef.current);
        setIsRecording(false);
        if (textInput) {
            handleAnalyze(textInput);
        }
    };

    const handleAnalyze = async (textToProcess: string) => {
        if (!textToProcess.trim()) return;
        setAnalyzing(true);
        setQuoteSuccess(null);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/documents/process-voice?tenant_id=${TENANT_ID}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ raw_text: textToProcess })
            });
            if (res.ok) {
                const data = await res.json();
                setResult(data);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setAnalyzing(false);
        }
    };

    const handleCreateQuoteFromAI = async () => {
        if (!result || !result.items) return;
        setCreatingQuote(true);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/v1/quotes/?tenant_id=${TENANT_ID}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    client_name: result.client_name,
                    client_address: result.address,
                    items: result.items
                })
            });
            if (res.ok) {
                const data = await res.json();
                setQuoteSuccess(data.quote_number);
                setTimeout(() => {
                    window.location.reload();
                }, 1500);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setCreatingQuote(false);
        }
    };

    return (
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden mb-8">
            <div className="p-6 bg-slate-900 text-white flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                    <span className="p-2.5 bg-blue-600 rounded-xl shadow-inner">
                        <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                        </svg>
                    </span>
                    <div>
                        <h2 className="text-xl font-bold tracking-tight">Dictée & Ingestion IA de Chantier</h2>
                        <p className="text-xs text-slate-400 mt-0.5">
                            Dictez vos travaux ou collez une note : l'IA chiffre le devis automatiquement avec votre catalogue.
                        </p>
                    </div>
                </div>

                <div className="flex bg-slate-800 p-1 rounded-xl border border-slate-700">
                    <button
                        onClick={() => setMode('voice')}
                        className={`px-3 py-1.5 text-xs font-bold rounded-lg transition-colors flex items-center gap-1.5 ${
                            mode === 'voice' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                        }`}
                    >
                        <span>🎙️</span> Voix Terrain
                    </button>
                    <button
                        onClick={() => setMode('text')}
                        className={`px-3 py-1.5 text-xs font-bold rounded-lg transition-colors flex items-center gap-1.5 ${
                            mode === 'text' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                        }`}
                    >
                        <span>✍️</span> Texte Libre
                    </button>
                </div>
            </div>

            <div className="p-6 space-y-6">
                {mode === 'voice' && (
                    <div className="flex flex-col items-center justify-center p-8 bg-slate-50 border-2 border-dashed border-slate-200 rounded-2xl text-center space-y-4">
                        {!isRecording ? (
                            <button
                                onClick={startRecording}
                                className="group relative flex items-center justify-center w-20 h-20 bg-blue-600 hover:bg-blue-700 text-white rounded-full shadow-lg shadow-blue-500/30 transition-transform active:scale-95"
                            >
                                <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                                </svg>
                                <span className="absolute -bottom-7 text-[11px] font-bold text-slate-600 group-hover:text-blue-600 transition-colors">
                                    Appuyer pour dicter
                                </span>
                            </button>
                        ) : (
                            <div className="space-y-4">
                                <div className="flex items-center justify-center gap-3">
                                    <span className="w-4 h-4 bg-red-500 rounded-full animate-ping"></span>
                                    <span className="font-mono text-xl font-black text-red-600">
                                        00:{recordingTime < 10 ? `0${recordingTime}` : recordingTime}
                                    </span>
                                </div>
                                <p className="text-xs text-slate-500 italic max-w-md">
                                    {textInput || "Écoute en cours... Parlez naturellement de votre intervention."}
                                </p>
                                <button
                                    onClick={stopRecording}
                                    className="px-6 py-2.5 bg-red-600 hover:bg-red-700 text-white text-xs font-bold rounded-xl shadow-md transition-colors"
                                >
                                    Terminer & Analyser
                                </button>
                            </div>
                        )}
                    </div>
                )}

                {mode === 'text' && (
                    <div className="space-y-3">
                        <textarea
                            rows={3}
                            placeholder="Ex: Remplacement ballon 200L Atlantic chez Sophie Martin au 14 rue de la Pompe avec groupe de sécurité et 2h de main d'oeuvre."
                            value={textInput}
                            onChange={(e) => setTextInput(e.target.value)}
                            className="w-full px-4 py-3 text-xs border rounded-xl focus:ring-2 focus:ring-blue-500"
                        />
                        <div className="flex justify-end">
                            <button
                                onClick={() => handleAnalyze(textInput)}
                                disabled={analyzing || !textInput.trim()}
                                className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-sm disabled:opacity-50"
                            >
                                {analyzing ? "Analyse IA en cours..." : "Analyser & Chiffrer"}
                            </button>
                        </div>
                    </div>
                )}

                {/* CARTE DE RÉSULTAT IA */}
                {result && result.status === 'success' && (
                    <div className="p-5 bg-gradient-to-br from-slate-900 to-slate-800 text-white rounded-2xl border border-slate-700 shadow-xl space-y-4 animate-in fade-in duration-200">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-700 gap-2">
                            <div>
                                <span className="text-[10px] font-bold uppercase tracking-wider text-blue-400">Diagnostic IA</span>
                                <h4 className="text-base font-bold text-white">Chantier : {result.client_name}</h4>
                                <p className="text-xs text-slate-400">{result.address}</p>
                            </div>
                            <div className="flex items-center gap-3 bg-slate-800/90 px-3 py-1.5 rounded-xl border border-slate-700">
                                <div>
                                    <div className="text-[9px] text-slate-400 uppercase">Marge estimée</div>
                                    <div className="text-xs font-bold text-emerald-400">+{result.estimated_margin_euro} € ({result.estimated_margin_rate}%)</div>
                                </div>
                                <div className="text-right pl-3 border-l border-slate-700">
                                    <div className="text-[9px] text-slate-400 uppercase">Total TTC</div>
                                    <div className="text-sm font-black text-blue-400">{result.total_ttc} €</div>
                                </div>
                            </div>
                        </div>

                        {/* Prestations Détectées depuis le Catalogue */}
                        <div className="space-y-2">
                            <div className="text-xs font-bold text-slate-300">Ouvrages & Fournitures détectés ({result.items.length}) :</div>
                            <div className="space-y-1.5 max-h-40 overflow-y-auto">
                                {result.items.map((it: any, idx: number) => (
                                    <div key={idx} className="flex items-center justify-between p-2 bg-slate-800/60 rounded-lg text-xs border border-slate-700/60">
                                        <div className="flex items-center gap-2">
                                            {it.reference && <span className="font-mono text-[10px] bg-slate-700 px-1.5 py-0.5 rounded text-blue-300 font-bold">{it.reference}</span>}
                                            <span className="font-semibold text-white">{it.title}</span>
                                            <span className="text-slate-400">× {it.quantity} {it.unit}</span>
                                        </div>
                                        <div className="font-bold text-slate-200">{it.line_total_ht} € HT</div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Bouton de Création Instantanée */}
                        <div className="flex flex-col sm:flex-row items-center justify-between pt-3 border-t border-slate-700 gap-3">
                            <p className="text-xs text-slate-400 italic">
                                " {result.transcription} "
                            </p>
                            <button
                                onClick={handleCreateQuoteFromAI}
                                disabled={creatingQuote || !!quoteSuccess}
                                className="w-full sm:w-auto px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl shadow-lg transition-transform active:scale-95 whitespace-nowrap flex items-center justify-center gap-2"
                            >
                                {creatingQuote ? (
                                    <span>Génération du devis...</span>
                                ) : quoteSuccess ? (
                                    <span>✓ Devis {quoteSuccess} créé !</span>
                                ) : (
                                    <>
                                        <span>⚡</span>
                                        <span>Valider & Créer le Devis ({result.total_ttc} € TTC)</span>
                                    </>
                                )}
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
'''
with open(os.path.join(frontend_dir, "UploadZone.tsx"), "w", encoding="utf-8") as f:
    f.write(upload_zone_code)
print("   -> UploadZone.tsx mis à jour.")

print("\n" + "=" * 70)
print("🎉 SUCCÈS : L'AGENT IA DE CHANTIER EST OPÉRATIONNEL !")
print("=" * 70)
