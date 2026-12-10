# ⚡ ArtisanFlow AI — ERP & Fintech BTP

Solution ERP & Fintech tout-en-un pour les artisans du BTP.
Automatise le cycle complet du chantier : de la saisie vocale/photo sur le terrain jusqu'au bilan comptable et export DGFiP.

---

## 🛠️ Architecture des Flux Métiers

### 🔵 Axe 1 : Ingestion Chantier → Devis → Signature → Acompte 30%
1. **Ingestion IA Multi-modale** :
   - Audio / Note vocale (Whisper + Normalisation phonétique BTP).
   - Fichier PDF / Facture / Photo de situation (Vision OCR).
   - Saisie manuelle directe assistée par catalogue de prix.
2. **Génération de Devis Intelligent** :
   - Matching automatique du catalogue fournisseur (évite les doublons de MO).
   - Taux de TVA contextuels (10% rénovation / 20% neuf / 5.5% énergie).
   - Mentions légales obligatoires (Art. L.441-10 C.Com & Assurance Décennale Spinetta Art. L.241-1 C.Assurances).
3. **Signature Électronique** :
   - Validation client instantanée.
   - Génération automatique de la **Facture d'Acompte 30%** (`FAC-AC30-...`) dès signature.

---

### 🟢 Axe 2 : Réception de Chantier → Solde 70% → Conformité Légale
1. **PV de Réception de Chantier (Art. 1792-6 C.Civil)** :
   - Constat d'achèvement des travaux sans réserves / avec réserves.
   - Déclenchement officiel des garanties (Parfait achèvement, Biennale, Décennale Spinetta).
2. **Facture de Solde (70%) conforme CGI Art. 289** :
   - Déduction automatique et explicite de l'acompte de 30% déjà encaissé (`-30% Acompte versé à la signature`).
   - Net commercial et net à payer certifié.
3. **Pack Administratif & Fiscal 100% Automatisé** :
   - **CERFA 13948*05** : Attestation simplifiée TVA BTP pré-remplie.
   - **Fichier FEC DGFiP (Art. A.47 A-1 LPF)** : Export comptable 18 colonnes normé (comptes 411000, 706000, 445710/11/12).

---

## 🚀 Démarrage Rapide (Windows PowerShell)

### 1. Démarrer le Backend FastAPI
```powershell
cd C:\Users\jeanc\artisanflow-ai\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000