from pydantic import BaseModel, Field
from typing import List, Optional
from app.agents.document_agent import ExtractedInvoiceData
from app.models import QualityResult


class QualityReport(BaseModel):
    result: QualityResult
    score: int = Field(..., description="Score global de qualité sur 100")
    checks_passed: List[str] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)


class QualityAgent:
    """Agent de contrôle qualité qui valide la cohérence des extractions."""

    def verify_extraction(self, data: ExtractedInvoiceData) -> QualityReport:
        anomalies = []
        checks_passed = []

        # 1. Vérification de la complétude
        if not data.document_number:
            anomalies.append("Numéro de document manquant.")
        else:
            checks_passed.append("Numéro de document présent.")

        if not data.amount_ttc_cents:
            anomalies.append("Montant TTC manquant.")
        else:
            checks_passed.append("Montant TTC présent.")

        # 2. Vérification mathématique déterministe (HT + TVA ≈ TTC)
        if data.amount_ht_cents and data.vat_rate and data.amount_ttc_cents:
            expected_vat = int(data.amount_ht_cents * (data.vat_rate / 100))
            expected_ttc = data.amount_ht_cents + expected_vat
            # Tolérance de 5 centimes pour les arrondis
            if abs(expected_ttc - data.amount_ttc_cents) > 5:
                anomalies.append(
                    f"Incohérence mathématique: HT ({data.amount_ht_cents/100:.2f}€) + "
                    f"TVA {data.vat_rate}% != TTC ({data.amount_ttc_cents/100:.2f}€)"
                )
            else:
                checks_passed.append("Calcul HT + TVA = TTC exact.")

        # 3. Vérification des taux de TVA français valides
        valid_vat_rates = [0.0, 2.1, 5.5, 10.0, 20.0]
        if data.vat_rate is not None and round(data.vat_rate, 1) not in valid_vat_rates:
            anomalies.append(f"Taux de TVA inhabituel: {data.vat_rate}%.")
        elif data.vat_rate is not None:
            checks_passed.append(f"Taux de TVA conforme ({data.vat_rate}%).")

        # 4. Calcul du résultat global
        if not anomalies:
            result = QualityResult.passed
            score = 100
        elif len(anomalies) <= 2 and data.amount_ttc_cents:
            result = QualityResult.flagged
            score = 70
        else:
            result = QualityResult.rejected
            score = 30

        return QualityReport(
            result=result,
            score=score,
            checks_passed=checks_passed,
            anomalies=anomalies
        )